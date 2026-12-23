# LegalEase AI — Intelligent Legal Document Translator

**Legal Documents Made Simple.**  
LegalEase AI is a responsive, AI-powered legal document analysis web application that extracts text from uploaded photos, scanned images, or PDFs of legal documents and translates complex legal terminology into simple, everyday English — while preserving original meaning, conditions, dates, amounts, and citations.

> **Disclaimer:** LegalEase AI provides simplified explanations for informational purposes only. It does not replace professional legal advice. Consult a qualified lawyer before making important legal decisions.

---

## Features

- **Modern Legal-Tech UI (React.js + Tailwind CSS)** — Warm cream/off-white palette with dark navy and subtle gold accents, smooth animations, editorial serif + sans typography, and responsive desktop/tablet/mobile layouts.
- **Document Upload & Preview** — Drag & drop JPG, PNG, WEBP, BMP, TIFF, scanned photographs, and PDF documents (up to 15 MB) with live preview, replace, and remove controls.
- **Multi-Tier OCR & Text Extraction**
  1. **Native PDFs**: Page-by-page extraction via `pypdf`.
  2. **Vision LLM OCR** *(when API key configured)*: Verbatim transcription via OpenAI, OpenRouter, or Gemini Vision.
  3. **Tesseract OCR** *(when Tesseract binary installed)*: Preprocessed with Pillow (orientation, autocontrast, sharpening, denoising).
  4. **Windows Built-in OCR (Offline)**: Zero-install WinRT `Windows.Media.Ocr.OcrEngine` fallback on Windows 10/11.
  5. **Image Quality Validation**: Detects corrupt, blank, low-resolution, or unreadable images and shows actionable errors instead of inventing text.
- **Side-by-Side Analysis Results**
  - **Section A — Original Legal Text**: Extracted page-by-page with interactive color-coded highlights for legal terms (`indemnify`, `hold harmless`, `lessee`, `lessor`, `liquidated damages`, `arbitration`, `lock-in period`, etc.).
  - **Section B — Simple Explanation**: Clause-by-clause everyday English preserving amounts, parties, deadlines, and exceptions, plus expandable original quotes.
  - **Structured Insights**: Important Points, Responsibilities, Payment Conditions, Penalties, Potential Risks (High/Medium/Low), Important Dates & Deadlines, Uncertainties, and Legal Glossary.
- **Document-Grounded AI Legal Assistant (RAG Chatbot)**
  - Uses **LangChain** `RecursiveCharacterTextSplitter` with page & section metadata.
  - Uses **Sentence Transformers** (`all-MiniLM-L6-v2`) dense embeddings.
  - Uses **FAISS** when `faiss-cpu` is installed, or a persisted **NumPy cosine-similarity vector store** (`.npz`) out of the box.
  - Cites **page numbers and section references** on every answer.
  - Explicitly refuses to invent answers when the uploaded document does not contain the requested information.
- **Additional Features**
  - Login / Sign Up authentication (SQLite + salted PBKDF2-SHA256 + signed HMAC tokens).
  - Document analysis history stored in SQLite.
  - **Download simplified explanation as PDF** (clean navy-and-gold PDF-1.4 report generator, zero extra dependencies).
  - **Copy simplified text** to clipboard.
  - **Secure deletion**: Removes the uploaded file from disk, vector store files, chunks, chat history, and SQLite row.
  - **Multilingual architecture**: English active initially; ready for Hindi, Tamil, Telugu, Kannada, Malayalam, Marathi, Bengali, and Gujarati once an LLM API key is configured.

---

## Project Structure

```text
legalease-ai/
├── backend/
│   ├── main.py             # ASGI API server (Starlette / FastAPI-compatible on Uvicorn)
│   ├── config.py           # Environment config, API keys, supported languages
│   ├── database.py         # SQLite persistence (users, docs, chunks, chat)
│   ├── auth.py             # PBKDF2-SHA256 password hashing & HMAC tokens
│   ├── ocr_service.py      # PDF + Vision LLM + Tesseract + Windows OCR + quality checks
│   ├── legal_analyzer.py   # LLM analysis & local NLP demo-mode analyzer
│   ├── rag_service.py      # LangChain splitter + SentenceTransformers + FAISS/NumPy RAG
│   ├── pdf_report.py       # Downloadable PDF report builder
│   └── sample_data.py      # Auto-generates sample PDF & PNG lease documents
├── frontend/
│   ├── index.html          # React 18 + Tailwind CSS entrypoint
│   ├── styles.css          # Theme tokens, legal-term highlights, animations
│   └── app.js              # Full React SPA (Home, Upload, Results, RAG Chat, History, Auth)
├── sample_docs/            # Sample residential lease PDF and PNG photo
├── requirements.txt
├── .env.example
├── start_legalease.bat     # One-click Windows launcher
└── README.md
```

---

## Quick Start

### 1. Run Immediately (Local Demo Mode — No API Key Required)

From inside `legalease-ai/`:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Or double-click `start_legalease.bat`.

Then open **http://127.0.0.1:8000** in your browser.

> **Demo Mode Transparency:** When no LLM API key is configured, LegalEase AI runs in clearly labelled **Demo Mode (Local NLP Engine)**. Text extraction (PDF / Windows OCR / Tesseract), Sentence Transformers RAG retrieval, citations, PDF export, history, and deletion are all real and operate directly on your uploaded document — no hardcoded fake results are used.

### 2. Enable Full LLM Reasoning, Vision OCR & Indian Languages

Copy `.env.example` to `.env` and set **one** of:

```env
OPENAI_API_KEY=your_openai_key
# OR
OPENROUTER_API_KEY=your_openrouter_key
# OR
GEMINI_API_KEY=your_gemini_key
```

### 3. Optional Enhancements

Install optional packages listed in `requirements.txt` for FAISS indexing, Tesseract Python bindings, FastAPI OpenAPI docs, or ReportLab:

```powershell
pip install -r requirements.txt
```

*(Note: When `fastapi` is installed, you can run directly with `uvicorn backend.main:app`. The server currently uses Starlette — FastAPI's underlying ASGI engine — so it launches immediately with the packages already installed on this machine.)*

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Backend mode, OCR engines, RAG backend, supported languages |
| `GET` | `/api/samples` | List built-in sample legal documents |
| `POST` | `/api/samples/{pdf\|png}/analyze` | Analyze a built-in sample document |
| `POST` | `/api/auth/signup` | Create user account |
| `POST` | `/api/auth/login` | Sign in and receive bearer token |
| `GET` | `/api/auth/me` | Fetch current signed-in user |
| `POST` | `/api/documents/analyze` | Upload & analyze JPG/PNG/PDF (`multipart/form-data`) |
| `GET` | `/api/documents` | List analyzed document history |
| `GET` | `/api/documents/{doc_id}` | Full document text, analysis JSON, and chat history |
| `GET` | `/api/documents/{doc_id}/file` | Serve original uploaded file preview |
| `GET` | `/api/documents/{doc_id}/report` | Download simplified explanation as PDF |
| `DELETE` | `/api/documents/{doc_id}` | Securely delete file, vectors, chunks, and DB record |
| `POST` | `/api/documents/{doc_id}/chat` | Ask a grounded RAG question with page/section citations |
