# SignSure AI
### Multilingual AI-Powered Property Document Intelligence & Legal Risk Analysis

<p align="center">
  <strong>Understand Before You Sign — Intelligent Document Analysis, Hidden Risk Detection, Ownership Consistency & Grounded Legal Assistance.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi" />
  <img src="https://img.shields.io/badge/ML-Scikit--learn-F7931E?logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/MySQL-Database-4479A1?logo=mysql&logoColor=white" />
  <img src="https://img.shields.io/badge/RAG-Legal%20Assistant-7B61A8" />
  <img src="https://img.shields.io/badge/Agentic%20AI-Multi--Agent-00A67E" />
  <img src="https://img.shields.io/badge/OCR-Tesseract-4285F4" />
  <img src="https://img.shields.io/badge/Docker-Deployment-2496ED?logo=docker" />
</p>

---

## Overview

**SignSure AI** is an AI-powered multilingual property-document intelligence platform designed to help individuals understand property documents before signing or entering into a real-estate transaction.

Property transactions involve multiple legal documents, including sale deeds, rental agreements, lease deeds, ownership extracts, powers of attorney, property tax receipts, and encumbrance certificates.

Understanding these documents requires identifying important clauses, interpreting legal terminology, checking ownership information, and recognizing potentially risky conditions.

SignSure AI addresses these challenges through a coordinated multi-agent architecture that combines machine learning, Natural Language Processing (NLP), Retrieval-Augmented Generation (RAG), OCR, rule-based reasoning, and optional Large Language Model (LLM) integration.

The platform analyses uploaded documents and generates an understandable property intelligence report in three languages:

- **English**
- **Hindi**
- **Marathi**

Instead of simply extracting document text, SignSure AI examines the information across multiple stages to identify potential risks, explain clauses, compare documents, and provide contextual legal references.

Its objective is to make property-document analysis more understandable, structured, and accessible.

## The Problem

Property transactions often involve complicated documentation and legal terminology that can be difficult for ordinary buyers, tenants, and property owners to interpret.

Several challenges make document verification difficult:

| Challenge | Description |
|---|---|
| Complex Legal Language | Important terms and conditions are difficult for non-legal users to understand. |
| Hidden Risky Clauses | Unfavourable termination, penalty, indemnity, and refund conditions may go unnoticed. |
| Ownership Inconsistency | Names, survey numbers, property details, and identifiers may differ across documents. |
| Document Verification | Checking ownership claims against official records requires reliable external sources. |
| Language Barriers | Property documents may be difficult to understand for users unfamiliar with English legal terminology. |
| Missing Information | Important obligations or supporting documents may be absent. |
| Scanned Documents | Image-based documents require OCR before meaningful analysis can take place. |

Traditional document readers primarily extract text without providing a complete understanding of the relationships, obligations, and risks within the documents.

SignSure AI addresses these challenges through a structured document intelligence pipeline combining classification, clause analysis, risk screening, verification, consistency checking, and legal knowledge retrieval.

## Key Features

### 1. Intelligent Document Classification

- Automatically identifies supported property-document categories.
- Uses TF-IDF features and a LinearSVC classification baseline.
- Combines machine learning predictions with keyword-based rules.
- Extracts document-specific information for downstream analysis.

Supported document categories include:

- Sale Deed
- Rental Agreement
- Lease Agreement
- Power of Attorney
- Ownership-related documents
- Property Tax Receipt
- Encumbrance Certificate

### 2. Multi-Agent Document Intelligence

SignSure AI uses six specialised agents operating through a controlled, fixed execution workflow.

Each agent handles a specific responsibility:

| Agent | Responsibility |
|---|---|
| Document Agent | Document classification, entity extraction and QR decoding |
| Clause Agent | Clause segmentation and categorisation |
| Risk Agent | Hidden-risk screening and clause explanations |
| Verification Agent | Ownership and identifier verification checks |
| Consistency Agent | Cross-document comparison and legal knowledge retrieval |
| Report Agent | Consolidates results into a structured intelligence report |

The agents interact through a whitelisted tool registry.

Every tool execution records its agent name, execution status, and processing time, producing an execution trace for the final report.

### 3. Clause Intelligence & NLP

- Segments documents into meaningful clauses.
- Identifies obligations and conditional statements.
- Extracts important entities and identifiers.
- Categorises clauses based on their purpose.
- Identifies important figures, amounts, percentages, dates, and durations.
- Generates simplified explanations for complex legal terminology.

### 4. Hidden Risk Detection

SignSure AI identifies potentially unfavourable clauses through multiple analysis techniques.

**Risk detection includes:**

- One-sided termination conditions.
- Non-refundable deposits and payment restrictions.
- Unusual penalties and default interest.
- Broad indemnity clauses.
- Waiver of legal rights.
- Unilateral rent or price changes.
- Unusual lock-in periods.
- Property title-related concerns.
- Irrevocable or excessive authority.
- Missing obligations and document-level contradictions.

**Risk analysis combines:**

1. Explainable rule-based detection.
2. Numeric anomaly checks.
3. TF-IDF semantic similarity against known risky clause patterns.
4. Missing-term and contradiction analysis.

Each identified risk includes its category, severity, explanation, and a suggested point for further review.

### 5. Multilingual Legal Explanation

SignSure AI supports three languages:

- English
- Hindi
- Marathi

Features include:

- Language-specific clause explanations.
- Localised risk descriptions.
- Translated property intelligence reports.
- Multilingual legal assistant interactions.
- Ability to switch the language of an existing analysis without uploading the documents again.

Curated language templates provide deterministic explanations, while optional LLM integration can generate contextual explanations.

### 6. RAG-Powered Legal Assistant

The platform includes a document-aware legal assistant that uses Retrieval-Augmented Generation.

Key capabilities:

- Retrieves relevant passages from uploaded property documents.
- Searches a legal knowledge base containing relevant legal references.
- Supports document-specific and multi-document questions.
- Provides contextual answers based on retrieved information.
- Supports jurisdiction-aware retrieval.
- Includes similarity thresholds to avoid using low-confidence passages.
- Supports conversational follow-up questions.

The retrieval engine uses TF-IDF-based search and can optionally use multilingual Sentence Transformers embeddings.

Gemini and Groq can be configured for LLM-generated responses, with a deterministic fallback when an LLM is unavailable.

### 7. Ownership & Document Consistency Checks

- Extracts property-related identifiers and ownership information.
- Compares information across multiple uploaded documents.
- Identifies potential name, survey number, and property-detail mismatches.
- Checks Power of Attorney authority with negation-aware matching.
- Performs fuzzy matching for relevant identifiers.
- Supports QR-code extraction and domain checks.
- Provides a configurable external official-records provider integration.

**Important:** A document match or consistency result is not equivalent to government-certified ownership verification. Official verification remains disabled by default.

### 8. OCR & Scanned Document Processing

- Extracts text from supported PDF documents.
- Supports scanned documents and image-based uploads through OCR.
- Uses Tesseract OCR.
- Supports English, Hindi, and Marathi OCR language configurations.
- Handles PDF, DOCX, TXT, PNG, JPG, and TIFF uploads.
- Detects unreadable or garbled document text.

### 9. Property Intelligence Reports

The platform generates structured reports containing:

- Overall screening risk.
- Document classification and confidence.
- Extracted entities.
- Simplified clause explanations.
- Flagged risky clauses.
- Ownership verification status.
- Cross-document inconsistencies.
- Missing document information.
- Extracted financial and legal charges.
- Relevant legal references.
- Recommended next steps.
- Multi-agent execution trace.

Reports can be downloaded in HTML, JSON, and English-language PDF formats.

### 10. Secure User & Document Management

- User registration and login.
- Password hashing.
- JWT-based authentication.
- User-specific document analysis history.
- Protected document access.
- Analysis deletion and document cleanup.
- Audit logging for relevant user activities.
- Configurable file upload limits.
- API rate limiting for authentication attempts.

---

## System Architecture

SignSure AI follows a multi-agent architecture in which uploaded documents pass through specialised processing stages before a consolidated property intelligence report is generated.

```mermaid
flowchart TD
    A["User"] --> B["Frontend Interface"]
    B --> C["FastAPI Backend"]
    C --> D["Authentication & Document Upload"]

    D --> E["OCR & Text Extraction"]
    E --> F["Document Agent"]

    F --> G["Document Classification"]
    F --> H["Entity Extraction"]
    F --> I["QR Code Analysis"]

    G --> J["Clause Agent"]
    H --> J

    J --> K["Clause Segmentation & NLP"]

    K --> L["Risk Agent"]
    L --> M["Hidden Risk Detection"]
    L --> N["Multilingual Explanations"]

    M --> O["Verification Agent"]
    N --> O

    O --> P["Ownership & Identifier Checks"]

    P --> Q["Consistency Agent"]
    Q --> R["Cross-Document Comparison"]
    Q --> S["Legal Knowledge Retrieval"]

    R --> T["Report Agent"]
    S --> T

    T --> U["Property Intelligence Report"]

    U --> V["HTML / PDF / JSON Export"]
    U --> W["MySQL Database"]

    X["Legal Assistant"] --> Y["RAG Retrieval"]
    Y --> Z["Uploaded Documents & Legal Knowledge Base"]
    Z --> AA["Optional Gemini / Groq LLM"]
    AA --> X
```

## How SignSure AI Works

The system follows a controlled multi-stage document processing lifecycle.

| Stage | Processing | Purpose |
|---|---|---|
| 1. User Authentication | JWT Authentication | Securely identifies the user |
| 2. Document Upload | FastAPI | Accepts supported property documents |
| 3. Text Extraction | PDF Processing + OCR | Extracts readable document content |
| 4. Document Analysis | Document Agent | Classifies documents and extracts entities |
| 5. Clause Analysis | Clause Agent | Segments and categorises legal clauses |
| 6. Risk Screening | Risk Agent | Detects potentially unfavourable conditions |
| 7. Verification | Verification Agent | Performs ownership and identifier checks |
| 8. Consistency Analysis | Consistency Agent | Identifies mismatches across documents |
| 9. Legal Retrieval | RAG Engine | Retrieves relevant legal references |
| 10. Report Generation | Report Agent | Consolidates findings into a final report |

### Multi-Agent Execution Workflow

**Document Agent**

Classifies the uploaded documents, extracts entities, and processes available QR information.

**Clause Agent**

Identifies meaningful clauses and organises them into structured categories.

**Risk Agent**

Analyses the clauses for potentially risky conditions and generates simplified explanations.

**Verification Agent**

Checks available ownership information, identifiers, and verification evidence.

**Consistency Agent**

Compares multiple documents and retrieves relevant legal knowledge.

**Report Agent**

Combines the results into a multilingual property intelligence report with risk indicators, discrepancies, legal references, and suggested next steps.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | MySQL 8.4, SQLite development fallback |
| ORM | SQLAlchemy |
| Machine Learning | Scikit-learn, TF-IDF, LinearSVC |
| NLP | Regex-based Clause Processing, Entity Extraction |
| Semantic Analysis | TF-IDF, Cosine Similarity |
| RAG | Legal Knowledge Base, Contextual Retrieval |
| Embeddings | Optional Sentence Transformers |
| Agentic Architecture | Six Specialised Agents, Controlled Tool Registry |
| LLM Integration | Google Gemini, Groq, Optional Anthropic-Compatible Provider |
| OCR | Tesseract, Pytesseract |
| Document Processing | PyPDF, PDFPlumber, Python-DOCX |
| Fuzzy Matching | RapidFuzz |
| Authentication | JWT, bcrypt |
| Report Generation | ReportLab, HTML, JSON |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |

## Repository Structure

```text
SignSure-AI-Multilingual-property-document-intelligence/
│
├── app/
│   ├── data/
│   │   └── legal_kb.json          # Legal knowledge base
│   │
│   ├── services/
│   │   ├── agents.py              # Multi-agent orchestration
│   │   ├── charges.py             # Financial charge extraction
│   │   ├── classifier.py          # Document classification
│   │   ├── clauses.py             # Clause segmentation and NLP
│   │   ├── consistency.py         # Cross-document comparison
│   │   ├── docqa.py               # Document question answering
│   │   ├── embed.py               # Optional semantic embeddings
│   │   ├── llm.py                 # LLM provider integration
│   │   ├── localize.py            # Multilingual report localisation
│   │   ├── matching.py            # Fuzzy and authority matching
│   │   ├── ocr.py                 # OCR and text extraction
│   │   ├── rag.py                 # Legal RAG retrieval
│   │   ├── report_render.py       # HTML and PDF reports
│   │   ├── risk.py                # Hidden-risk detection
│   │   ├── training_data.py       # Classifier training data
│   │   ├── translator.py          # Clause explanations
│   │   └── verification.py        # Ownership verification
│   │
│   ├── config.py                  # Application configuration
│   ├── database.py                # Database connection
│   ├── main.py                    # FastAPI application and routes
│   ├── models.py                  # Database models
│   └── security.py                # Authentication and security
│
├── data/                          # Runtime data directory
│
├── frontend/
│   ├── css/
│   │   └── app.css
│   ├── js/
│   │   ├── app.js
│   │   └── i18n.js
│   ├── favicon.svg
│   └── index.html
│
├── samples/
│   ├── standard/                  # Standard multilingual documents
│   ├── 01_sale_deed.pdf
│   ├── 02_ownership_7_12_extract.pdf
│   ├── 03_rental_agreement_risky.pdf
│   ├── 04_power_of_attorney.pdf
│   ├── 05_property_tax_receipt.pdf
│   ├── 06_encumbrance_certificate.pdf
│   └── ...                        # Additional test documents
│
├── scripts/
│   ├── make_samples.py
│   └── make_standard_pdfs.py
│
├── tests/
│   ├── test_api.py
│   ├── test_assistant_pages.py
│   ├── test_charges.py
│   ├── test_conversational.py
│   ├── test_docqa.py
│   ├── test_garbled.py
│   ├── test_llm_chain.py
│   ├── test_localization.py
│   ├── test_services.py
│   └── test_standard_docs.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run_local.sh
├── README.md
├── TESTING.md
└── How to Run.txt
```

## API Documentation

SignSure AI exposes REST APIs through FastAPI.

Interactive API documentation is available through:

`http://localhost:8000/docs`

### Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check application and database health |
| GET | `/api/meta` | Retrieve supported languages, states, and upload configuration |
| POST | `/api/auth/register` | Register a new user |
| POST | `/api/auth/login` | Authenticate an existing user |
| GET | `/api/auth/me` | Retrieve the authenticated user's profile |
| PUT | `/api/auth/me` | Update user profile and preferred language |
| GET | `/api/analyses` | Retrieve previous analyses |
| POST | `/api/analyses` | Upload and analyse property documents |
| GET | `/api/analyses/{aid}` | Retrieve a specific analysis |
| POST | `/api/analyses/{aid}/language` | Switch the language of an existing analysis |
| DELETE | `/api/analyses/{aid}` | Delete an analysis and its stored documents |
| GET | `/api/analyses/{aid}/report.html` | Download HTML report |
| GET | `/api/analyses/{aid}/report.pdf` | Download English PDF report |
| GET | `/api/analyses/{aid}/report.json` | Download structured JSON report |
| GET | `/api/documents` | Retrieve uploaded document information |
| GET | `/api/documents/{did}/file` | Access an uploaded document |
| POST | `/api/assistant` | Ask document-aware legal questions |

---

## Installation & Setup

### Prerequisites

- Python 3.10 or a compatible project-supported version.
- Git.
- MySQL 8.4 (for MySQL deployment).
- Docker Desktop (for containerised deployment).
- Tesseract OCR with English, Hindi, and Marathi language data for multilingual scanned-document processing.
- Gemini and/or Groq API credentials for optional LLM-powered features.

### 1. Clone the Repository

```bash
git clone https://github.com/PratikshaDharne/SignSure-AI-Multilingual-property-document-intelligence.git

cd SignSure-AI-Multilingual-property-document-intelligence
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local environment file:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Configure the required environment variables:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Application authentication secret |
| `DATABASE_URL` | Database connection string |
| `GEMINI_API_KEY` | Optional Gemini integration |
| `GROQ_API_KEY` | Optional Groq fallback |
| `LLM_PROVIDERS` | Configured LLM provider order |
| `RECORDS_PROVIDER` | Official-records integration mode |
| `RECORDS_API_URL` | External official-records API URL |
| `RECORDS_API_KEY` | External records API credential |
| `MAX_UPLOAD_MB` | Maximum permitted upload size |
| `OCR_LANGS` | OCR language configuration |

**Important:** Never upload your actual `.env` file, API keys, database passwords, or authentication secrets to GitHub.

### 5. Run the Application Locally

For local development, the project provides:

```bash
./run_local.sh
```

Alternatively, on Windows PowerShell:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open the application:

`http://localhost:8000`

FastAPI interactive documentation:

`http://localhost:8000/docs`

The default local configuration uses SQLite. MySQL can be configured through `DATABASE_URL`.

### 6. Run Using Docker

Configure the `.env` file with secure secrets and database passwords, then execute:

```bash
docker compose up --build -d
```

To stop the containers:

```bash
docker compose down
```

To stop containers and remove persisted Docker volumes:

```bash
docker compose down -v
```

**Warning:** The last command deletes the persisted database and application data volumes.

The Docker Compose configuration includes:

| Service | Technology |
|---|---|
| Application | FastAPI + Frontend + OCR |
| Database | MySQL 8.4 |
| Persistent Storage | Docker Volumes |

Default application URL:

`http://localhost:8000`

---

## Testing & Evaluation

SignSure AI includes an automated testing suite covering its API, document analysis services, risk detection, localisation, legal assistant, and document-processing workflows.

The test suite covers:

| Testing Area | What It Validates |
|---|---|
| API Testing | Authentication, analysis endpoints, and application responses |
| Document Classification | Supported document categories |
| Clause Analysis | Clause extraction and explanations |
| Risk Detection | Identification of potentially risky conditions |
| Document Consistency | Cross-document comparison |
| Legal Assistant | Contextual question answering |
| Localisation | English, Hindi, and Marathi output |
| OCR & Text Processing | Document extraction and garbled-text handling |
| LLM Integration | Provider and fallback workflows |
| Standard Documents | Analysis of standard multilingual documents |

Run the automated tests:

```bash
python -m pytest -q
```

For detailed setup and manual test scenarios, refer to `TESTING.md`.

---

## Security & Privacy Considerations

SignSure AI incorporates several security-related mechanisms:

- Password hashing using bcrypt.
- JWT-based user authentication.
- Protected user-specific document access.
- Authentication rate limiting.
- Configurable upload-size restrictions.
- File-type validation.
- Audit logging.
- Configurable external verification integration.

### Important Limitations

1. **Official ownership verification:** Disabled by default. The application does not independently certify property ownership without a configured and trusted official-records provider.

2. **Legal knowledge base:** The current knowledge base is a starter collection of 29 paraphrased entries, with coverage mainly focused on Maharashtra. It requires legal-professional review and expansion.

3. **Machine learning models:** The document classifier is a baseline trained using synthetic templates. Clause extraction and risk detection use rule-based and TF-IDF approaches. They are not substitutes for professionally validated legal NLP models.

4. **Multilingual explanations:** Hindi and Marathi explanations use curated templates for supported clause categories. Native-language and legal review is recommended.

5. **Risk assessment:** Risk labels are automated screening indicators, not legal conclusions or legal advice.

6. **Document privacy:** Uploaded documents are stored in the application data volume without encryption by default. Production deployment requires encrypted storage, HTTPS, and a suitable document-retention policy.

7. **LLM integration:** LLM-powered explanations and answers are optional. Deterministic fallbacks are provided when configured providers are unavailable.

8. **PDF export:** PDF report generation is currently supported for English reports. Hindi and Marathi reports can be exported as HTML and printed to PDF.

**Legal Disclaimer:** SignSure AI is an experimental property-document screening and intelligence platform. It does not certify legal ownership, guarantee the authenticity of documents, or replace professional legal advice. Always consult a qualified property lawyer and verify property information through appropriate official sources before completing a transaction.

---

## Future Enhancements

Potential directions for extending SignSure AI include:

- Integration with additional trusted government land-record services.
- Expansion of the legal knowledge base across Indian states.
- Legal-BERT and transformer-based document classification.
- Advanced multilingual semantic retrieval.
- Improved named entity recognition for Indian property documents.
- More comprehensive document authenticity checks.
- Advanced cross-document relationship analysis.
- Improved scanned-document processing.
- Expanded legal datasets and evaluation benchmarks.
- Enhanced audit controls and encrypted document storage.

## Why SignSure AI?

Property documents should not be understood only by people familiar with legal terminology.

SignSure AI focuses on making complex property documentation easier to analyse by combining **Machine Learning, NLP, RAG, OCR, and Multi-Agent AI** into a single document intelligence workflow.

From identifying the document type and explaining individual clauses to screening hidden risks and comparing ownership information, the platform aims to help users make more informed decisions before signing.

**Understand the document. Identify the risks. Verify the evidence. Sign with greater awareness.**

---

## Author

**Pratiksha Dharne**

B.Tech – Artificial Intelligence & Data Science  
Vishwakarma Institute of Technology, Pune

- GitHub: [@PratikshaDharne](https://github.com/PratikshaDharne)
- Project: [SignSure AI](https://github.com/PratikshaDharne/SignSure-AI-Multilingual-property-document-intelligence)
- Portfolio: [Visit Portfolio](https://pratiksha-portfolio-e3i9ezzjr-pratikshadharne26-3388s-projects.vercel.app/)

---

<p align="center">
  <strong>SignSure AI</strong>
  <br/>
  Understand Before You Sign.
  <br/>
  Building accessible and intelligent property-document analysis for everyone.
</p>
