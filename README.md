#project :
## ContractSense
               AI-Powered Contract & Legal Document Risk Analyzer

A production-ready AI system that analyzes contracts and legal documents, extracts key
clauses, detects risks with confidence scores, generates plain-English summaries, and
answers natural-language questions about the document — all through a Streamlit web app.

---

## Features Implemented

| Requirement                          | Status   | Notes
|--------------------------------------|----------|
| Secure User Authentication           | ✅      | Register/login, bcrypt password hashing, role-based access (`user`/`admin`)                            |
| Account Management                   | ✅      | Profile settings, password change, account information management                                      |
| Document Upload (PDF/DOCX/TXT/Image) | ✅      | Validated for type and size before processing                                                          |
| OCR for Scanned Documents            | ✅      | Automatic OCR using Tesseract for scanned PDFs and image-based documents                               |
| AI Document Analysis                 | ✅      | Contract type, parties, dates, payment terms, clauses — via Groq LLM                                   |
| Risk Detection                       | ✅      | Missing clauses, high-risk conditions, ambiguous terms, red flags — each with confidence + explanation |
| AI Summary                           | ✅      | Executive summary, obligations, dates, recommended actions                                             |
| Semantic Search (RAG)                | ✅      | FAISS + sentence-transformers embeddings, grounded LLM answers                                         |
| AI Insights Dashboard                | ✅      | Totals, average risk, high-risk docs, frequent risk types, history (Plotly)                            |
| Report Generation                    | ✅      | PDF (ReportLab) and DOCX (python-docx) export                                                          |
| Document History                     | ✅      | Per-user history of uploads and analyses                                                               |
| Admin Panel                          | ✅      | User management, stats, document oversight, system logs                                                |


**Bonus implemented:**

✅ OCR support for scanned PDFs and image documents
✅ RAG-based Question Answering (FAISS semantic search)
✅ User Account Settings & Password Change
---

## Architecture

```
contract_risk_analyzer/
├── app.py                     # Streamlit entry point
├── config.py                  # Configuration & secrets
├── database.py                # SQLite schema and queries
├── auth.py                    # Registration, login, roles
├── account.py                 # User profile & password management
├── document_processor.py      # PDF/DOCX/TXT/Image extraction + OCR
├── ai_analyzer.py             # Groq prompts and analysis
├── semantic_search.py         # FAISS + embeddings
├── report_generator.py        # PDF & DOCX reports
├── dashboard.py               # Analytics dashboard
├── admin_panel.py             # Admin management
├── sample_documents/
├── requirements.txt
└── .streamlit/
```

**Why this structure:** each file owns exactly one responsibility (auth, data, AI,
documents, reporting, UI), so the AI logic can be tested, swapped, or extended
(e.g. swapping Groq for OpenAI) without touching the UI or database layers.

### AI Workflow
Upload
   │
   ▼
Validate File
   │
   ▼
Extract Text
   ├── Native Text Extraction
   └── OCR (Scanned PDFs / Images)
          │
          ▼
──────────────────────────────────────────────
│ AI Field Extraction                        │
│ AI Risk Detection                          │
│ AI Summary Generation                      │
──────────────────────────────────────────────
          │
          ▼
Save Results → Dashboard → Report Export

Semantic Search

Document
   │
Chunk
   │
Embeddings
   │
FAISS Index
   │
Relevant Chunks
   │
LLM Answer


Each AI call uses a dedicated, tightly-scoped prompt (see `ai_analyzer.py`) instructing
the model to return strict JSON, which is parsed defensively (handles markdown-fenced
output) so the pipeline degrades gracefully rather than crashing on malformed responses.

### Risk Scoring Logic
Each finding has a `severity` (Low/Medium/High/Critical) and a `confidence` (0–1) from
the LLM. The overall score is a confidence-weighted average of severity weights, with a
small boost for the number of findings (more issues = larger risk surface), capped at 100.
This keeps the score explainable — you can always trace it back to the individual findings.

---

## Setup Instructions

### 1. Clone and install

```bash
git clone https://github.com/<your-username>/contract-risk-analyzer.git
cd contract-risk-analyzer
pip install -r requirements.txt
```

### 2. Get a free Groq API key

Sign up at [console.groq.com](https://console.groq.com) and create an API key.

### 3. Configure secrets

**Local development:**
```bash
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# then edit .streamlit/secrets.toml and paste your key
```

**Streamlit Cloud:** paste the same content into your app's *Settings → Secrets*.

### 4. Run

```bash
streamlit run app.py
```


## Testing
Sample contracts are provided in `sample_documents/`:
- `sample_nda.txt` — a well-drafted mutual NDA (should score low risk)
- `sample_service_agreement.txt` — a deliberately loose agreement with vague payment
  terms, no fixed dates, and a blanket liability exclusion (should score high risk,
  useful for demonstrating risk detection during evaluation)


## Models & APIs Used
| Purpose       | Technology                                 |  Why                      |
| ------------- | ------------------------------------------ | ------------------------  |
| AI Analysis   | Groq (`llama-3.3-70b-versatile`)           | Fast structured responses |
| Embeddings    | sentence-transformers (`all-MiniLM-L6-v2`) | Free local embeddings     |
| Vector Search | FAISS                                      | Lightweight semantic retrieval
| PDF Parsing   | PyMuPDF                                    | Accurate text extraction  |
| DOCX Parsing  | python-docx                                | Microsoft Word support    |
| OCR           | Tesseract OCR + pytesseract + Pillow       | Scanned PDF and image support
| Reports       | ReportLab + python-docx                    | Professional PDF/DOCX reports


