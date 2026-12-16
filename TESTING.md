# Run without Docker + test guide

## 1. Install prerequisites
- **Python 3.10 or newer** (check: `python --version`; on Mac/Linux `python3 --version`)
- **Tesseract OCR** (only needed for scanned PDFs and images; text PDFs, DOCX and TXT work without it)
  - Windows: install from https://github.com/UB-Mannheim/tesseract/wiki (tick Hindi and Marathi) and add it to PATH
  - Mac: `brew install tesseract tesseract-lang`
  - Ubuntu/Debian: `sudo apt install tesseract-ocr tesseract-ocr-hin tesseract-ocr-mar`

## 2. Start the app
Open a terminal in the unzipped `signsure-ai` folder.

**Mac / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt opencv-python-headless
uvicorn app.main:app --port 8000
```
**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt opencv-python-headless
uvicorn app.main:app --port 8000
```
(`./run_local.sh` does the Mac/Linux steps in one go.)

Wait for `SignSure AI ready`, then open **http://localhost:8000**. It uses a local SQLite file in `data/`, so no database setup is needed. Stop with Ctrl+C.

Optional: run the automated tests with `python -m pytest -q` (7 should pass).

## 3. Test scenarios (files are in the `samples/` folder; each exists as .pdf and .txt)
Register an account first, then **New analysis**. Pick language and state (Maharashtra).

### Scenario A — risky rental plus full ownership set
Upload together: `01_sale_deed.pdf`, `02_ownership_7_12_extract.pdf`, `03_rental_agreement_risky.pdf`, `04_power_of_attorney.pdf`, `05_property_tax_receipt.pdf`, `06_encumbrance_certificate.pdf`.
Expect:
- Each file classified correctly (sale deed, ownership record, rental agreement, power of attorney, tax receipt, encumbrance certificate).
- **Overall risk: High.** Rental agreement flags: non-refundable deposit, one-sided termination, sole discretion, 5% per month penalty, unilateral rent change, broad indemnity, waiver of rights, entry without notice, 11-month lock-in, inconsistent rent amounts (Rs. 25,000 vs 28,000), no stamp/registration reference. Sale deed flags "as is where is" title and waiver of rights.
- **Ownership tab:** owner name, survey number 45/2, property ID and area are consistent; the power-of-attorney check shows a **mismatch** because it forbids selling. Official record check says **not checked** (no records API configured). Nothing is "verified" — that is intended.
- Switch the language dropdown to हिन्दी and मराठी on the analysis page: explanations and report text change.

### Scenario B — mismatched seller and records
Upload together: `B1_sale_deed_mismatch.pdf`, `B2_ownership_7_12_other_owner.pdf`.
Expect: **Discrepancies found** — seller Vikram Kulkarni does not match record owner Suresh Pawar, survey numbers 78/1 vs 78/2 differ, areas differ (900 sq ft ≈ 84 sq m vs 150 sq m).

### Scenario C — clean lease (low-risk baseline)
Upload `C1_lease_deed_clean.pdf` alone.
Expect: low risk, few or no flags (a refundable deposit, 90-day mutual notice, arbitration). Missing-document list suggests ownership proof, encumbrance certificate and tax receipt.

### Scenario D — OCR
Upload `07_scanned_tax_receipt.png`. Expect it to be read by OCR (the Overview shows "OCR used") and classified as a property tax receipt. Needs Tesseract installed.

### Scenario F — standard-format specimen deeds in English, Hindi and Marathi (`samples/standard/`)
Six properly laid-out documents (each also as `.txt` with the exact same text):
`SaleDeed_English/Hindi/Marathi.pdf` and `RentalAgreement_English/Hindi/Marathi.pdf`. Upload any one, or all three of a kind (set the explanation language to match).
Expect:
- **Sale deeds:** classified as Sale deed, parties Vendor = Ramesh Patil / रमेश पाटिल, Purchaser = Sunita Deshmukh / सुनीता देशमुख, survey number 45/2, area 1,200 sq ft, amounts picked up, stamp/registration/witness detected. **Low risk** (a balanced deed). Upload the English and Hindi sale deeds together: names are in different scripts, so the name comparison will say it cannot confirm they match (transliteration is not handled).
- **Rental agreements:** classified as Rental agreement, Landlord = Anjali Mehta / अंजलि मेहता, Tenant = Rahul Verma / राहुल वर्मा. **Medium risk**: (1) lock-in clause that makes the tenant pay the unexpired rent, (2) 2% per month late-payment interest. English also shows one "semantically similar" flag. The deposit clause (3 months, refundable) and the 30-day mutual notice are deliberately fair, so they are not flagged.
- Hindi/Marathi PDFs are read with OCR (their text layer cannot be read reliably). **Install the Tesseract `hin` and `mar` packs for good results.** Without `mar`, Marathi PDFs may lose a name or a number; the `.txt` copies always analyse cleanly.

### Scenario E — your own files
Try a real rental agreement as PDF/DOCX/photo. Remove personal data you do not want stored; files are saved under `data/uploads`.

## 4. Questions for the Legal Assistant
Choose state **Maharashtra** unless noted. Answers come only from the built-in knowledge base with citations.
1. Does a lease for more than one year need registration?
2. What happens if a sale deed is not registered?
3. Can I buy property through a general power of attorney?
4. Does a power of attorney end when the owner dies?
5. How much notice is needed to end a month-to-month tenancy?
6. Are penalty clauses in a contract always enforceable?
7. What is a 7/12 extract and does it prove ownership?
8. Do leave and licence agreements need registration in Maharashtra?
9. What does an encumbrance certificate not show?
10. Is a property tax receipt proof of ownership?
11. What protections does RERA give a flat buyer?
12. How can I tell if a QR code on a document is fake?
13. What is the usual security deposit for a rental?
14. What does indemnity mean?
15. Hindi: `किराया समझौते की रजिस्ट्री ज़रूरी है क्या?`
16. Marathi: `पावर ऑफ अटॉर्नी वरून खरेदी वैध आहे का?`
17. Out-of-scope check: `Who won the cricket match?` — it should say it could not find this in the knowledge base.

(Hindi/Marathi answers quote the English sources with a localised introduction; the cited legal text itself stays in English.)

## 5. Other things to try
- Dashboard: reopen and delete a past analysis.
- Final report tab: download HTML, JSON and (English only) PDF.
- Upload a `.exe` or empty file: you should get a clear error.
- Register a second account: it cannot see the first account's analyses.
- API docs: http://localhost:8000/docs

## 6. Troubleshooting
- `ModuleNotFoundError`: the virtual environment is not active — activate it and rerun `pip install`.
- Port busy: use `--port 8010` and open that port.
- Scan or image fails or reads badly: install Tesseract (step 1) and use a clear, straight, high-resolution image.
- Hindi/Marathi OCR needs the `hin` and `mar` Tesseract language packs.

## Preferred language (new)

Choose English / हिन्दी / मराठी on the **Register** form. That choice is saved as your preferred language and drives everything:
the whole interface, the clause-by-clause "Understanding" page (simple language, with amounts, durations and percentages
shown in your language, e.g. "₹25,000", "6 महिने"), the risk titles/reasons/suggestions, ownership-verification and comparison text,
next steps and the downloadable report. You can still switch language on any analysis from the top bar, or change your default in Profile.

Test: register with Marathi → upload `samples/03_rental_agreement_risky.pdf` → open *समज* (Understanding) and *जोखीम विश्लेषण* (Risk).
Stays in English by design: names and file names, the quoted original clause text, and the legal-reference / assistant source passages (the legal knowledge base is English-only).

## Legal Assistant now answers from ALL your uploaded documents (new)

Open **Legal assistant**. By default it searches every document you have uploaded (or pick one analysis in the first dropdown).
Each answer is a plain sentence built from the document's own text, followed by the verbatim quote and file name.
General law questions also show "Legal background" from the knowledge base. If a fact is not in your documents it says so instead of guessing.

Try (after uploading `samples/08_rental_agreement_bandra.txt` plus a few other samples):
- What was starting date of agreement for the flat of Bandara?  → 1 June 2025 (spelling is fuzzy-matched to "Bandra")
- When does the Bandra agreement end?  → calculated 30 April 2026 (clearly labelled as calculated)
- What is the security deposit for the Bandra flat?  → Rs. 3,30,000
- What is the notice period?  → one line per document
- Who is the seller?   /   बांद्रा फ्लॅटचे भाडे किती आहे (choose Marathi)
- What was the start date for the flat in Kalyan?  → "could not find Kalyan in any of your documents"
Optional: set `GEMINI_API_KEY` (and `GROQ_API_KEY` as fallback) in `.env` for fuller natural-language answers (order: Gemini -> Groq -> built-in templates); it is still restricted to passages from your documents.

## If a Hindi/Marathi PDF shows Latin gibberish ("fafere atec | sa aes HAT ...")

Some government/typed PDFs store Devanagari with legacy fonts, so the hidden text layer is Latin gibberish. SignSure AI now detects this
and reads the page image with OCR instead. This needs the Tesseract language packs:
`sudo apt install tesseract-ocr tesseract-ocr-hin tesseract-ocr-mar` (macOS: `brew install tesseract tesseract-lang`).
Without them the upload is rejected with a clear message instead of producing meaningless analysis. A clear scan/photo also works.

## Legal Assistant, reference-style features (new)

- **Page + paragraph citations**: each fact shows `file (page 2 · P2-1)`, the exact quote, and an **Open file** link that opens your PDF at that page.
- **Choose documents**: expand "Documents to search" and tick one, several, or all.
- **Minimum match** slider: passages scoring below it are not used; if nothing reaches it you get a "low confidence" notice instead of a guess.
- **Ranked passages**: expand to see the top matches with scores.
- **Voice question** (🎤, Chrome/Edge): speaks in English/Hindi/Marathi depending on the language selector.
- **Recent questions** chips are remembered in your browser.
- **Hybrid retrieval**: TF-IDF + keyword overlap + language boost, plus multilingual semantic embeddings
  (`paraphrase-multilingual-mpnet-base-v2`) if you `pip install sentence-transformers` (optional; set `EMBEDDINGS=off` to disable).
  Without it the lexical engine is used. Note: page numbers exist only for PDFs uploaded with this version.

## Conversational Legal Assistant + Charges table (new)

**Assistant (needs GEMINI_API_KEY and/or GROQ_API_KEY in .env):** the AI first works out what you mean (it understands "flat 502", "floor"/"storey",
follow-ups like "is there any document about this place?"), reads your documents (whole pages when they are small, the best passages when large)
and answers like a person, e.g. *"Flat No. 502 is on the fifth floor of Sai Residency. The deed doesn't say how many floors the building has."*
Under the answer you see the file, page and the exact quote it relied on (marked if the quote could not be confirmed), plus an Open file link.
Chat memory covers the last few turns. Without any key (or if Gemini and Groq both fail) it falls back to a basic template answer and shows a tip.

Try: "Flat No. 502 is on which floor?" → "Village Hadapsar, is there any document about this place?" → "What is the total price and how was it paid?"

**Charges & prices tab / report section:** a separate table of every amount or percentage in your documents: charge type, amount, how often,
when it applies (e.g. *2% per month - if payment is delayed (beyond 7 days)*, *deposit forfeited if the tenant leaves before 24 months*) and the exact clause with page.
It is in the HTML/PDF report too, in English, Hindi and Marathi. Try `samples/03_rental_agreement_risky.pdf`.
