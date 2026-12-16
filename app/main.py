import logging
import re
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from . import models
from .config import ALLOWED_EXT, CORS_ORIGINS, FRONTEND_DIR, MAX_UPLOAD_MB, UPLOAD_DIR
from .database import Base, SessionLocal, engine, get_db
from .security import create_token, current_user, hash_password, verify_password
from .services import docqa, agents, classifier, rag, report_render
from .services.ocr import GarbledTextError, extract_text
from .services.translator import LANGS

log = logging.getLogger("signsure")
logging.basicConfig(level=logging.INFO)

STATES = ["Maharashtra", "Gujarat", "Karnataka", "Delhi", "Tamil Nadu", "Telangana", "Uttar Pradesh", "Rajasthan", "West Bengal", "Other"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@asynccontextmanager
async def lifespan(app):
    for attempt in range(30):  # wait for MySQL in docker-compose
        try:
            Base.metadata.create_all(engine)
            break
        except Exception as ex:
            log.warning("DB not ready (%s), retrying...", type(ex).__name__)
            time.sleep(2)
    else:
        raise RuntimeError("Database unavailable")
    classifier.get_model()  # train / load once at boot
    log.info("SignSure AI ready")
    yield


app = FastAPI(title="SignSure AI", version="1.0.0", lifespan=lifespan)
if CORS_ORIGINS:
    app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    if not request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache"  # always revalidate the frontend so updates show immediately
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    if not request.url.path.startswith("/api/") or request.url.path.endswith(".html"):
        resp.headers.setdefault("Content-Security-Policy",
                                "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
    return resp


_hits = defaultdict(deque)


def rate_limit(request: Request, limit=10, window=60):
    ip = request.client.host if request.client else "?"
    q = _hits[ip]
    now = time.time()
    while q and q[0] < now - window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many attempts. Please wait a minute.")
    q.append(now)


def audit(db: Session, user_id, action, detail=""):
    db.add(models.AuditLog(user_id=user_id, action=action, detail=detail[:2000]))
    db.commit()


# ---------- schemas ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=190)
    password: str = Field(min_length=8, max_length=128)
    preferred_language: str = "en"


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileIn(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    preferred_language: Optional[str] = None


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=600)
    language: str = "en"
    state: Optional[str] = None
    analysis_id: Optional[int] = None  # None = search ALL of the user's uploaded documents
    document_ids: Optional[List[int]] = None  # search only these documents (one, several or all when None)
    min_score: float = Field(default=0.2, ge=0.0, le=1.0)  # below this a passage is not used (low-confidence fallback)
    top_k: int = Field(default=5, ge=1, le=10)
    history: Optional[List[dict]] = None  # recent chat turns [{role: "user"|"assistant", text: "..."}] for follow-up questions


class LangIn(BaseModel):
    language: str


def user_out(u):
    return {"id": u.id, "name": u.name, "email": u.email, "preferred_language": u.preferred_language,
            "created_at": u.created_at.isoformat() if u.created_at else None}


# ---------- meta ----------
@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(sql_text("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    return {"languages": LANGS, "states": STATES, "kb_version": rag.KB_VERSION, "max_upload_mb": MAX_UPLOAD_MB,
            "allowed_extensions": sorted(ALLOWED_EXT)}


# ---------- auth ----------
@app.post("/api/auth/register")
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(request)
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Invalid email address")
    if db.query(models.User).filter_by(email=email).first():
        raise HTTPException(409, "An account with this email already exists")
    u = models.User(name=body.name.strip(), email=email, password_hash=hash_password(body.password),
                    preferred_language=body.preferred_language if body.preferred_language in LANGS else "en")
    db.add(u)
    db.commit()
    audit(db, u.id, "register")
    return {"token": create_token(u.id), "user": user_out(u)}


@app.post("/api/auth/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(request)
    u = db.query(models.User).filter_by(email=body.email.strip().lower()).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    audit(db, u.id, "login")
    return {"token": create_token(u.id), "user": user_out(u)}


@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return user_out(user)


@app.put("/api/auth/me")
def update_me(body: ProfileIn, user=Depends(current_user), db: Session = Depends(get_db)):
    if body.name:
        user.name = body.name.strip()
    if body.preferred_language in LANGS:
        user.preferred_language = body.preferred_language
    db.commit()
    return user_out(user)


# ---------- analyses ----------
def _summary(a):
    r = a.result or {}
    return {"id": a.id, "title": a.title, "language": a.language, "overall_risk": a.overall_risk,
            "created_at": a.created_at.isoformat(), "documents": [d.filename for d in a.documents],
            "doc_types": [d.doc_type for d in a.documents], "summary": r.get("summary", "")}


def _own(db, user, aid) -> models.Analysis:
    a = db.get(models.Analysis, aid)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Analysis not found")
    return a


@app.get("/api/analyses")
def list_analyses(user=Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Analysis).filter_by(user_id=user.id).order_by(models.Analysis.id.desc()).limit(200).all()
    return [_summary(a) for a in rows]


@app.post("/api/analyses")
def create_analysis(files: List[UploadFile] = File(...), language: str = Form("en"), state: str = Form(""),
                    title: str = Form(""), user=Depends(current_user), db: Session = Depends(get_db)):
    if not files or len(files) > 10:
        raise HTTPException(422, "Upload between 1 and 10 files")
    docs, saved = [], []
    for f in files:
        ext = Path(f.filename or "").suffix.lower()
        if ext not in ALLOWED_EXT:
            raise HTTPException(415, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXT))}")
        data = f.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"{f.filename} exceeds {MAX_UPLOAD_MB} MB")
        if not data:
            raise HTTPException(422, f"{f.filename} is empty")
        path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
        path.write_bytes(data)
        try:
            text, ocr = extract_text(path)
        except Exception as ex:
            path.unlink(missing_ok=True)
            log.exception("extract failed")
            if isinstance(ex, GarbledTextError):
                raise HTTPException(422, f"{f.filename}: {ex}")
            raise HTTPException(422, f"Could not read {f.filename}: {type(ex).__name__}")
        if len(text.strip()) < 20:
            path.unlink(missing_ok=True)
            raise HTTPException(422, f"No readable text found in {f.filename}. Try a clearer scan.")
        name = Path(f.filename).name[:200]
        docs.append({"filename": name, "path": str(path), "text": text, "ocr_used": ocr})
        saved.append(path)
    lang = language if language in LANGS else "en"
    try:
        report = agents.run_pipeline(docs, lang, state or None)
    except Exception:
        log.exception("pipeline failed")
        for p in saved:
            p.unlink(missing_ok=True)
        raise HTTPException(500, "Analysis failed. Please try again.")
    a = models.Analysis(user_id=user.id, title=(title.strip() or docs[0]["filename"])[:200], language=lang,
                        overall_risk=report["overall_risk"], result=report)
    db.add(a)
    db.flush()
    for d, rd in zip(docs, report["documents"]):
        db.add(models.Document(analysis_id=a.id, filename=d["filename"], stored_path=d["path"], doc_type=rd["doc_type"],
                               doc_type_confidence=f"{rd['confidence']:.2f}", text=d["text"], ocr_used=int(d["ocr_used"]),
                               entities=rd["entities"]))
    db.commit()
    audit(db, user.id, "analysis_created", f"id={a.id} files={len(docs)}")
    return {"id": a.id, **_summary(a), "report": report}


@app.get("/api/analyses/{aid}")
def get_analysis(aid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    a = _own(db, user, aid)
    return {**_summary(a), "report": a.result}


@app.post("/api/analyses/{aid}/language")
def switch_language(aid: int, body: LangIn, user=Depends(current_user), db: Session = Depends(get_db)):
    """Multilingual mode: re-explain stored documents in another language (no re-upload / OCR)."""
    if body.language not in LANGS:
        raise HTTPException(422, "Unsupported language")
    a = _own(db, user, aid)
    docs = [{"filename": d.filename, "path": d.stored_path, "text": d.text, "ocr_used": bool(d.ocr_used)} for d in a.documents]
    report = agents.run_pipeline(docs, body.language, None)
    a.language, a.result, a.overall_risk = body.language, report, report["overall_risk"]
    db.commit()
    return {**_summary(a), "report": report}


@app.delete("/api/analyses/{aid}")
def delete_analysis(aid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    a = _own(db, user, aid)
    for d in a.documents:
        if d.stored_path:
            Path(d.stored_path).unlink(missing_ok=True)
    db.delete(a)
    db.commit()
    audit(db, user.id, "analysis_deleted", f"id={aid}")
    return {"ok": True}


@app.get("/api/analyses/{aid}/report.html")
def report_html(aid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    a = _own(db, user, aid)
    return Response(report_render.to_html(a.result), media_type="text/html",
                    headers={"Content-Disposition": f'attachment; filename="signsure-report-{aid}.html"'})


@app.get("/api/analyses/{aid}/report.pdf")
def report_pdf(aid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    a = _own(db, user, aid)
    if a.language != "en":
        raise HTTPException(400, "PDF export is available for English reports. Download the HTML report (prints to PDF in any language).")
    return Response(report_render.to_pdf(a.result), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="signsure-report-{aid}.pdf"'})


@app.get("/api/analyses/{aid}/report.json")
def report_json(aid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    a = _own(db, user, aid)
    return JSONResponse(a.result, headers={"Content-Disposition": f'attachment; filename="signsure-report-{aid}.json"'})


# ---------- documents (for the assistant's scope picker and "open PDF at page") ----------
@app.get("/api/documents")
def list_documents(user=Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Document, models.Analysis.title).join(models.Analysis, models.Document.analysis_id == models.Analysis.id) \
        .filter(models.Analysis.user_id == user.id).order_by(models.Document.id.desc()).limit(300).all()
    return [{"id": d.id, "filename": d.filename, "analysis_id": d.analysis_id, "analysis": title, "doc_type": d.doc_type,
             "pages": (d.text or "").count("\f") + 1 if (d.filename or "").lower().endswith(".pdf") else None} for d, title in rows]


@app.get("/api/documents/{did}/file")
def document_file(did: int, user=Depends(current_user), db: Session = Depends(get_db)):
    d = db.get(models.Document, did)
    if not d or not d.analysis or d.analysis.user_id != user.id or not d.stored_path or not Path(d.stored_path).exists():
        raise HTTPException(404, "Document file not found")
    ext = Path(d.stored_path).suffix.lower()
    mt = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".txt": "text/plain; charset=utf-8"}.get(ext, "application/octet-stream")
    return FileResponse(d.stored_path, media_type=mt, headers={"Content-Disposition": "inline"})


# ---------- legal assistant ----------
@app.post("/api/assistant")
def assistant(body: AskIn, user=Depends(current_user), db: Session = Depends(get_db)):
    st = body.state if body.state in STATES else None
    q = db.query(models.Document, models.Analysis.id).join(models.Analysis, models.Document.analysis_id == models.Analysis.id) \
        .filter(models.Analysis.user_id == user.id)
    if body.analysis_id:
        q = q.filter(models.Analysis.id == body.analysis_id)
    if body.document_ids:
        q = q.filter(models.Document.id.in_(body.document_ids[:200]))
    rows = q.order_by(models.Document.id.desc()).limit(300).all()
    docs = [{"id": d.id, "filename": d.filename, "text": d.text or "", "analysis_id": aid} for d, aid in rows]
    out = docqa.answer(body.question, docs, body.language if body.language in LANGS else "en", st, body.min_score, body.top_k, (body.history or [])[-6:])
    audit(db, user.id, "assistant_query", body.question[:300])
    return out


# ---------- frontend ----------
if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/favicon.svg", include_in_schema=False)
    def favicon():
        return FileResponse(FRONTEND_DIR / "favicon.svg", media_type="image/svg+xml")
