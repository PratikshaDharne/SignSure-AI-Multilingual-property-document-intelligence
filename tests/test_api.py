import os, tempfile
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{os.environ['DATA_DIR']}/t.db"
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

S = Path(__file__).resolve().parent.parent / "samples"


def client():
    return TestClient(app)


def test_full_flow():
    with TestClient(app) as c:
        assert c.get("/api/health").json()["status"] == "ok"
        assert c.get("/").status_code == 200
        assert c.post("/api/analyses").status_code in (401, 422)
        r = c.post("/api/auth/register", json={"name": "Test User", "email": "t@example.com", "password": "password123"})
        assert r.status_code == 200
        h = {"Authorization": "Bearer " + r.json()["token"]}
        assert c.post("/api/auth/register", json={"name": "Test User", "email": "t@example.com", "password": "password123"}).status_code == 409
        assert c.post("/api/auth/login", json={"email": "t@example.com", "password": "bad"}).status_code == 401
        names = ["01_sale_deed.pdf", "02_ownership_7_12_extract.pdf", "03_rental_agreement_risky.pdf", "04_power_of_attorney.pdf", "07_scanned_tax_receipt.png"]
        files = [("files", (n, (S / n).read_bytes())) for n in names]
        r = c.post("/api/analyses", files=files, data={"language": "hi", "state": "Maharashtra"}, headers=h)
        assert r.status_code == 200, r.text
        rep = r.json()["report"]
        types = {d["filename"]: d["doc_type"] for d in rep["documents"]}
        assert types["01_sale_deed.pdf"] == "sale_deed"
        assert types["03_rental_agreement_risky.pdf"] == "rental_agreement"
        assert types["04_power_of_attorney.pdf"] == "power_of_attorney"
        assert types["07_scanned_tax_receipt.png"] == "property_tax_receipt"
        assert rep["overall_risk"] == "high"
        assert rep["verification"]["overall"] != "verified"  # no official source configured
        assert any(c_["id"] == "poa" and c_["status"] == "mismatch" for c_ in rep["verification"]["checks"])
        aid = r.json()["id"]
        assert c.get(f"/api/analyses/{aid}", headers=h).status_code == 200
        assert len(c.get("/api/analyses", headers=h).json()) == 1
        assert c.post(f"/api/analyses/{aid}/language", json={"language": "mr"}, headers=h).json()["report"]["language"] == "mr"
        assert c.get(f"/api/analyses/{aid}/report.html", headers=h).status_code == 200
        assert c.get(f"/api/analyses/{aid}/report.pdf", headers=h).status_code == 400  # non-English
        c.post(f"/api/analyses/{aid}/language", json={"language": "en"}, headers=h)
        pdf = c.get(f"/api/analyses/{aid}/report.pdf", headers=h)
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
        a = c.post("/api/assistant", json={"question": "Does a lease for more than one year need registration?", "language": "en"}, headers=h).json()
        assert a["grounded"] and a["citations"]
        # isolation
        r2 = c.post("/api/auth/register", json={"name": "Other", "email": "o@example.com", "password": "password123"}).json()
        assert c.get(f"/api/analyses/{aid}", headers={"Authorization": "Bearer " + r2["token"]}).status_code == 404
        # validation
        assert c.post("/api/analyses", files=[("files", ("x.exe", b"abc"))], headers=h).status_code == 415
        assert c.delete(f"/api/analyses/{aid}", headers=h).status_code == 200
