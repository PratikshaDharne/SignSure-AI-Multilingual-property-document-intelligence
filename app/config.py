"""Central configuration, driven by environment variables."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
REPORT_DIR = DATA_DIR / "reports"
MODEL_DIR = DATA_DIR / "models"
FRONTEND_DIR = BASE_DIR / "frontend"
KB_DIR = Path(__file__).resolve().parent / "data"

for _d in (DATA_DIR, UPLOAD_DIR, REPORT_DIR, MODEL_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# DATABASE_URL e.g. mysql+pymysql://user:pass@db:3306/signsure
# Falls back to SQLite so the app still starts without MySQL (dev/test only).
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'signsure.db'}")

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "720"))

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))
ALLOWED_EXT = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}

# Optional LLM (any Anthropic-compatible key). Without it a deterministic
# rule-based simplifier is used, so the app works fully offline.
# LLM chain: Gemini first, then Groq if Gemini fails / is not configured. Anthropic is optional (add it to LLM_PROVIDERS).
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-5")
LLM_PROVIDERS = [x.strip().lower() for x in os.getenv("LLM_PROVIDERS", "gemini,groq").split(",") if x.strip()]
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "40"))

# Official-records provider: "none" (default) never marks anything verified.
RECORDS_PROVIDER = os.getenv("RECORDS_PROVIDER", "none")
RECORDS_API_URL = os.getenv("RECORDS_API_URL", "")
RECORDS_API_KEY = os.getenv("RECORDS_API_KEY", "")

CORS_ORIGINS = [o for o in os.getenv("CORS_ORIGINS", "").split(",") if o]
OCR_LANGS = os.getenv("OCR_LANGS", "eng+hin+mar")
