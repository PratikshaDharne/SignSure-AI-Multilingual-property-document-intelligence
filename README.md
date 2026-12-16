# SignSure AI — Understand before you sign

Multilingual (English / हिन्दी / मराठी) property-document intelligence: classification, clause explanations, hidden-risk screening, ownership consistency checks, a RAG legal assistant and downloadable reports.

## Run (Docker — recommended)
```bash
cp .env.example .env        # then edit SECRET_KEY and the DB passwords
docker compose up --build -d
# open http://localhost:8000
```
Services: `app` (FastAPI + frontend + OCR with Tesseract eng/hin/mar) and `db` (MySQL 8.4). Data persists in Docker volumes `dbdata` and `appdata`.

## Run without Docker
```bash
./run_local.sh              # uses SQLite, http://localhost:8000
# For OCR of images/scans install Tesseract (+ hin, mar language packs)
```
Set `DATABASE_URL=mysql+pymysql://user:pass@host:3306/db` to use MySQL.

## Test guide
See `TESTING.md` for step-by-step non-Docker setup, test scenarios and assistant questions.

## Try it
Register, choose **New analysis**, upload files from `samples/` (e.g. 01, 02, 03, 04 together). The risky rental agreement and a power of attorney that bars selling demonstrate the risk and verification modules. `07_scanned_tax_receipt.png` demonstrates OCR. Regenerate samples with `python scripts/make_samples.py`.

`samples/standard/` holds six deed-format specimens (Sale Deed and Rental Agreement in English, Hindi, Marathi); rebuild with `python scripts/make_standard_pdfs.py` (needs `pip install playwright && playwright install chromium`).

## Tests
`pip install -r requirements.txt && python -m pytest -q`

## Architecture
| Module | File | Approach |
|---|---|---|
| 1 Classification | `services/classifier.py` | TF-IDF + LinearSVC baseline blended with keyword rules |
| 2 Clause intelligence | `services/clauses.py` | Segmentation, regex NER, categories, obligations/conditions |
| 3 Risk detection | `services/risk.py` | 14 explainable rules, numeric anomaly checks, TF-IDF prototype similarity, missing-term and contradiction checks |
| 4 Translator | `services/translator.py` | Curated EN/HI/MR templates filled with clause figures; optional LLM |
| 5 Legal RAG | `services/rag.py`, `app/data/legal_kb.json` | TF-IDF vector search, jurisdiction filter, citations |
| 6 Verification | `services/verification.py`, `matching.py` | Fuzzy matching, POA authority (negation-aware), QR domain checks, pluggable official-records provider |
| 7 Agents | `services/agents.py` | Document, Clause, Risk, Verification, Consistency, Report agents in a fixed workflow using a whitelisted tool registry with a trace |

API docs: `/docs`. Frontend: `frontend/` (plain HTML/CSS/JS single-page app).

## Important limitations (read before production use)
1. **Official verification is off by default.** Nothing is marked "Verified" without an official source. Government land-record portals have no universal public API; to enable, point `RECORDS_PROVIDER=http` / `RECORDS_API_URL` at a licensed API returning `{found, owner, source, retrieved_at}` (see `verification.py`).
2. **The legal knowledge base is a starter set** (29 paraphrased entries, not counsel-reviewed). Have a lawyer verify and extend `app/data/legal_kb.json`; state coverage is mainly Maharashtra.
3. **Models are baselines.** The classifier trains on synthetic templates; clause NER is rule-based. For production accuracy, retrain or replace with spaCy / Legal-BERT / a transformer on real, labelled, anonymised documents. Hindi/Marathi explanations are curated templates (accurate for the covered clause categories, not free translation). Set `GEMINI_API_KEY` (primary) and/or `GROQ_API_KEY` (automatic fallback if Gemini fails) to enable LLM-written explanations and answers (grounded on the clause/retrieved text; falls back to templates if the call fails; not tested against a live key).
4. Risk labels are screening indicators, not legal conclusions. PDF export is English only (for Hindi/Marathi download the HTML report and print to PDF).
5. Put the app behind HTTPS (Caddy/nginx/cloud load balancer). Uploaded documents are stored unencrypted in the `appdata` volume; add disk encryption and a retention policy for real user data. Auth tokens are kept in browser localStorage.
6. The Docker image and compose file were written carefully but not built in the authoring environment (no Docker daemon); the app itself was tested natively.

## Language behaviour

The language chosen at registration (`preferred_language`) is the default for the UI and for every analysis. Engine output is localised
in `app/services/localize.py` (risk, verification, comparison) and `app/services/translator.py` (clause explanations).
Hindi/Marathi wording is machine-authored and should be reviewed by a native speaker / legal professional before production use.
