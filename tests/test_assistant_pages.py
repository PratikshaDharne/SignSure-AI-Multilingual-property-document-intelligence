"""Assistant over multi-page PDFs: page/paragraph citations, document scope, open-file endpoint, min-score fallback."""
import io
import os
import tempfile

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ.setdefault("DATABASE_URL", f"sqlite:///{os.environ['DATA_DIR']}/p.db")
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.main import app

PAGE1 = ["LEAVE AND LICENSE AGREEMENT", "This agreement is made at Mumbai on 20th day of May 2025 between Mr. Sunil Deshmukh (the Licensor) and",
         "Mrs. Priya Nair (the Licensee) for the flat no. 502, Sea Breeze Apartments, Bandra West, Mumbai."]
PAGE2 = ["1. The license period shall commence from 1st June 2025 and shall be for a period of 11 months.",
         "2. The Licensee shall pay a monthly license fee of Rs. 55,000/- on or before the 7th of every month.",
         "3. The Licensee has paid a refundable security deposit of Rs. 3,30,000/- returned within 30 days of vacating."]


def pdf(pages):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    for lines in pages:
        y = 800
        for ln in lines:
            c.drawString(40, y, ln); y -= 22
        c.showPage()
    c.save()
    return b.getvalue()


def test_page_citation_scope_and_file():
    with TestClient(app) as c:
        tok = c.post("/api/auth/register", json={"name": "Pg User", "email": "pg@example.com", "password": "password123"}).json()["token"]
        h = {"Authorization": "Bearer " + tok}
        r = c.post("/api/analyses", files=[("files", ("bandra_lease.pdf", pdf([PAGE1, PAGE2]), "application/pdf"))], headers=h)
        assert r.status_code == 200, r.text
        docs = c.get("/api/documents", headers=h).json()
        assert docs[0]["pages"] == 2
        did = docs[0]["id"]
        a = c.post("/api/assistant", json={"question": "What was starting date of agreement for the flat of Bandara?", "language": "en"}, headers=h).json()
        assert "1 June 2025" in a["answer"]
        s = a["doc_sources"][0]
        assert s["page"] == 2 and s["doc_id"] == did and s["para"].startswith("P2-")
        assert a["results"] and a["results"][0]["page"] in (1, 2)
        f = c.get(f"/api/documents/{did}/file", headers=h)
        assert f.status_code == 200 and f.content[:4] == b"%PDF"
        # scope: an empty/other selection finds nothing
        n = c.post("/api/assistant", json={"question": "monthly rent?", "language": "en", "document_ids": [9999]}, headers=h).json()
        assert n["doc_sources"] == []
        # another user cannot open the file
        t2 = c.post("/api/auth/register", json={"name": "Other", "email": "pg2@example.com", "password": "password123"}).json()["token"]
        assert c.get(f"/api/documents/{did}/file", headers={"Authorization": "Bearer " + t2}).status_code == 404
        # high min_score -> low-confidence fallback instead of weak passages
        z = c.post("/api/assistant", json={"question": "tell me about the colour of the sofa", "language": "en", "min_score": 0.9}, headers=h).json()
        assert z.get("low_confidence") is True
