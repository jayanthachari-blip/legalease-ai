"""
LegalEase AI — ASGI Backend Server (Starlette / FastAPI-compatible, powered by Uvicorn).

Endpoints:
- GET  /api/health
- GET  /api/samples
- POST /api/samples/{sample_type}/analyze
- POST /api/auth/signup
- POST /api/auth/login
- GET  /api/auth/me
- POST /api/documents/analyze          (multipart file upload + OCR + analysis + RAG indexing)
- GET  /api/documents                  (analysis history)
- GET  /api/documents/{doc_id}         (full document + extracted text + analysis + chat history)
- GET  /api/documents/{doc_id}/file    (serve original uploaded file preview)
- GET  /api/documents/{doc_id}/report  (download simplified explanation PDF)
- DELETE /api/documents/{doc_id}       (secure deletion: disk file + vectors + SQLite rows)
- POST /api/documents/{doc_id}/chat    (grounded RAG Q&A with page/section references)
"""
from __future__ import annotations

from contextlib import asynccontextmanager
import mimetypes
import uuid
from pathlib import Path
from typing import Any, AsyncIterator, Dict, Optional

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from .auth import create_token, extract_bearer_token, hash_password, verify_password, verify_token
from .config import (
    ALLOWED_EXTENSIONS,
    ANALYSIS_ENGINE_VERSION,
    APP_NAME,
    APP_VERSION,
    FRONTEND_DIR,
    LEGAL_DISCLAIMER,
    MAX_UPLOAD_MB,
    SUPPORTED_LANGUAGES,
    UPLOAD_DIR,
    get_active_llm_provider,
)
from .database import (
    create_user,
    delete_document_record,
    get_chat_messages,
    get_document,
    get_user_by_email,
    get_user_by_id,
    init_db,
    list_documents,
    save_chat_message,
    save_chunks,
    save_document,
)
from .legal_analyzer import analyze_legal_document
from .ocr_service import OCRError, extract_document_text, get_ocr_capabilities
from .pdf_report import generate_analysis_pdf
from .rag_service import (
    answer_document_question,
    chunk_document_pages,
    delete_document_vectors,
    get_vector_backend_info,
    index_document_chunks,
)
from .sample_data import ensure_sample_documents


def _current_user(request: Request) -> Optional[Dict[str, Any]]:
    token = extract_bearer_token(request.headers.get("authorization"))
    if not token:
        return None
    payload = verify_token(token)
    if not payload:
        return None
    return get_user_by_id(payload.get("sub", ""))


def _process_and_store_document(
    file_path: Path,
    original_filename: str,
    stored_filename: str,
    mime_type: str,
    file_size: int,
    language: str,
    user_id: Optional[str],
    doc_id: str,
) -> Dict[str, Any]:
    # Step 1: OCR / PDF Text Extraction
    ocr_result = extract_document_text(file_path, mime_type)

    # Step 2 & 3: Legal Language Understanding & Plain-Language Translation
    analysis = analyze_legal_document(
        extracted_text=ocr_result["text"],
        pages=ocr_result["pages"],
        language=language,
    )
    if ocr_result.get("warnings"):
        analysis.setdefault("uncertainties", [])
        for w in ocr_result["warnings"]:
            if w not in analysis["uncertainties"]:
                analysis["uncertainties"].insert(0, w)

    # Save document record in SQLite
    file_type = "pdf" if file_path.suffix.lower() == ".pdf" else "image"
    saved = save_document(
        {
            "id": doc_id,
            "user_id": user_id,
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_type": file_type,
            "mime_type": mime_type,
            "file_size": file_size,
            "page_count": ocr_result["page_count"],
            "language": language,
            "ocr_engine": ocr_result["ocr_engine"],
            "ocr_confidence": ocr_result.get("confidence"),
            "extracted_text": ocr_result["text"],
            "pages": ocr_result["pages"],
            "analysis": analysis,
            "analysis_mode": analysis.get("mode", "local_demo"),
            "status": "analyzed",
        }
    )

    # Build RAG chunks and persist vector embeddings
    chunks = chunk_document_pages(doc_id, ocr_result["pages"])
    save_chunks(doc_id, chunks)
    rag_meta = index_document_chunks(doc_id, chunks)
    saved["rag_index"] = rag_meta
    saved["chat_messages"] = []
    return saved


# ---------------- Routes ----------------

async def health(request: Request) -> JSONResponse:
    provider = get_active_llm_provider()
    return JSONResponse(
        {
            "status": "ok",
            "app": APP_NAME,
            "version": APP_VERSION,
            "analysis_engine_version": ANALYSIS_ENGINE_VERSION,
            "llm_provider": provider,
            "mode": "llm" if provider != "demo" else "local_demo",
            "ocr": get_ocr_capabilities(),
            "rag": get_vector_backend_info(),
            "languages": SUPPORTED_LANGUAGES,
            "disclaimer": LEGAL_DISCLAIMER,
        }
    )


async def list_samples(request: Request) -> JSONResponse:
    paths = ensure_sample_documents()
    return JSONResponse(
        {
            "samples": [
                {
                    "id": "pdf",
                    "name": "Sample Residential Lease Agreement (PDF, 2 pages)",
                    "filename": paths["pdf"].name,
                    "type": "pdf",
                    "description": "Two-page rental contract with rent, security deposit, indemnification, lock-in period, penalties, and arbitration clauses.",
                },
                {
                    "id": "png",
                    "name": "Sample Lease Document Photo (PNG, OCR test)",
                    "filename": paths["png"].name,
                    "type": "image",
                    "description": "High-contrast photograph/image of Page 1 of a residential lease to test live OCR extraction.",
                },
            ]
        }
    )


async def analyze_sample(request: Request) -> JSONResponse:
    sample_type = request.path_params["sample_type"]
    paths = ensure_sample_documents()
    if sample_type not in paths:
        return JSONResponse({"error": "Sample document not found."}, status_code=404)

    language = request.query_params.get("language", "en").strip() or "en"
    src = paths[sample_type]
    doc_id = str(uuid.uuid4())
    stored_filename = f"{doc_id}{src.suffix.lower()}"
    dest = UPLOAD_DIR / stored_filename
    data = src.read_bytes()
    dest.write_bytes(data)

    mime_type = "application/pdf" if sample_type == "pdf" else "image/png"
    user = _current_user(request)
    try:
        saved = _process_and_store_document(
            file_path=dest,
            original_filename=src.name,
            stored_filename=stored_filename,
            mime_type=mime_type,
            file_size=len(data),
            language=language,
            user_id=user["id"] if user else None,
            doc_id=doc_id,
        )
        return JSONResponse({"document": saved})
    except OCRError as exc:
        if dest.exists():
            dest.unlink(missing_ok=True)
        return JSONResponse({"error": exc.message, "code": exc.code, "details": exc.details}, status_code=422)
    except Exception as exc:
        if dest.exists():
            dest.unlink(missing_ok=True)
        return JSONResponse({"error": f"Analysis failed: {exc}"}, status_code=500)


async def auth_signup(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if len(name) < 2:
        return JSONResponse({"error": "Please enter your full name."}, status_code=400)
    if "@" not in email or "." not in email:
        return JSONResponse({"error": "Please enter a valid email address."}, status_code=400)
    if len(password) < 6:
        return JSONResponse({"error": "Password must be at least 6 characters long."}, status_code=400)
    if get_user_by_email(email):
        return JSONResponse({"error": "An account with this email already exists."}, status_code=409)

    user_id = str(uuid.uuid4())
    user = create_user(user_id, name, email, hash_password(password))
    token = create_token(user_id, email, name)
    return JSONResponse({"user": user, "token": token}, status_code=201)


async def auth_login(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))
    record = get_user_by_email(email)
    if not record or not verify_password(password, record["password_hash"]):
        return JSONResponse({"error": "Invalid email or password."}, status_code=401)

    user = {
        "id": record["id"],
        "name": record["name"],
        "email": record["email"],
        "preferred_language": record["preferred_language"],
        "created_at": record["created_at"],
    }
    token = create_token(record["id"], record["email"], record["name"])
    return JSONResponse({"user": user, "token": token})


async def auth_me(request: Request) -> JSONResponse:
    user = _current_user(request)
    if not user:
        return JSONResponse({"user": None}, status_code=401)
    return JSONResponse({"user": user})


async def analyze_upload(request: Request) -> JSONResponse:
    try:
        form = await request.form()
    except Exception as exc:
        return JSONResponse({"error": f"Invalid upload request: {exc}"}, status_code=400)

    upload = form.get("file")
    language = str(form.get("language", "en") or "en").strip()

    if upload is None or not hasattr(upload, "read"):
        return JSONResponse({"error": "Please select a document file to upload."}, status_code=400)

    original_filename = Path(str(getattr(upload, "filename", "document"))).name
    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return JSONResponse(
            {
                "error": f"Unsupported file type '{ext}'. Please upload a JPG, PNG, WEBP, BMP, TIFF image or PDF document."
            },
            status_code=400,
        )

    data = await upload.read()
    if not data:
        return JSONResponse({"error": "The uploaded file is empty."}, status_code=400)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        return JSONResponse({"error": f"File exceeds maximum allowed size of {MAX_UPLOAD_MB} MB."}, status_code=413)

    mime_type = getattr(upload, "content_type", None) or mimetypes.guess_type(original_filename)[0] or (
        "application/pdf" if ext == ".pdf" else "image/png"
    )
    doc_id = str(uuid.uuid4())
    stored_filename = f"{doc_id}{ext}"
    dest = UPLOAD_DIR / stored_filename
    dest.write_bytes(data)

    user = _current_user(request)
    try:
        saved = _process_and_store_document(
            file_path=dest,
            original_filename=original_filename,
            stored_filename=stored_filename,
            mime_type=mime_type,
            file_size=len(data),
            language=language,
            user_id=user["id"] if user else None,
            doc_id=doc_id,
        )
        return JSONResponse({"document": saved})
    except OCRError as exc:
        dest.unlink(missing_ok=True)
        return JSONResponse({"error": exc.message, "code": exc.code, "details": exc.details}, status_code=422)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        return JSONResponse({"error": f"Failed to analyze document: {exc}"}, status_code=500)


async def get_history(request: Request) -> JSONResponse:
    user = _current_user(request)
    docs = list_documents(user_id=user["id"] if user else None)
    return JSONResponse({"documents": docs})


async def get_doc_detail(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    doc = get_document(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found."}, status_code=404)
    doc["chat_messages"] = get_chat_messages(doc_id)
    return JSONResponse({"document": doc})


async def get_doc_file(request: Request) -> Response:
    doc_id = request.path_params["doc_id"]
    doc = get_document(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found."}, status_code=404)
    file_path = UPLOAD_DIR / doc["stored_filename"]
    if not file_path.exists():
        return JSONResponse({"error": "Stored file is no longer available."}, status_code=404)
    return FileResponse(str(file_path), media_type=doc["mime_type"], filename=doc["original_filename"])


async def download_doc_report(request: Request) -> Response:
    doc_id = request.path_params["doc_id"]
    doc = get_document(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found."}, status_code=404)
    pdf_bytes = generate_analysis_pdf(doc)
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in Path(doc["original_filename"]).stem)[:50]
    headers = {"Content-Disposition": f'attachment; filename="LegalEase_{safe_stem}_Simplified.pdf"'}
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


async def delete_doc(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    stored_filename = delete_document_record(doc_id)
    if stored_filename is None:
        return JSONResponse({"error": "Document not found."}, status_code=404)

    # Securely delete uploaded file and vector store files
    file_path = UPLOAD_DIR / stored_filename
    try:
        if file_path.exists():
            file_path.unlink()
    except Exception:
        pass
    delete_document_vectors(doc_id)
    return JSONResponse({"deleted": True, "id": doc_id})


async def chat_with_doc(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    doc = get_document(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found."}, status_code=404)

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    question = str(body.get("question", "")).strip()
    language = str(body.get("language", doc.get("language", "en")) or "en").strip()
    if not question:
        return JSONResponse({"error": "Please enter a question about your document."}, status_code=400)

    # Persist user message
    user_msg = save_chat_message(
        msg_id=str(uuid.uuid4()),
        document_id=doc_id,
        role="user",
        content=question,
        citations=[],
        grounded=True,
        mode=doc.get("analysis_mode", "local_demo"),
    )

    # Retrieve relevant sections via RAG and generate grounded answer
    rag_response = answer_document_question(doc, question, language=language)
    assistant_msg = save_chat_message(
        msg_id=str(uuid.uuid4()),
        document_id=doc_id,
        role="assistant",
        content=rag_response["answer"],
        citations=rag_response["citations"],
        grounded=rag_response["grounded"],
        mode=rag_response["mode"],
    )
    return JSONResponse({"user_message": user_msg, "assistant_message": assistant_msg})


async def serve_spa(request: Request) -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"), media_type="text/html")


# Initialize database & sample documents on startup using Starlette lifespan
@asynccontextmanager
async def lifespan(app: Starlette) -> AsyncIterator[None]:
    init_db()
    ensure_sample_documents()
    yield


routes = [
    Route("/api/health", health, methods=["GET"]),
    Route("/api/samples", list_samples, methods=["GET"]),
    Route("/api/samples/{sample_type}/analyze", analyze_sample, methods=["POST"]),
    Route("/api/auth/signup", auth_signup, methods=["POST"]),
    Route("/api/auth/login", auth_login, methods=["POST"]),
    Route("/api/auth/me", auth_me, methods=["GET"]),
    Route("/api/documents/analyze", analyze_upload, methods=["POST"]),
    Route("/api/documents", get_history, methods=["GET"]),
    Route("/api/documents/{doc_id}", get_doc_detail, methods=["GET"]),
    Route("/api/documents/{doc_id}/file", get_doc_file, methods=["GET"]),
    Route("/api/documents/{doc_id}/report", download_doc_report, methods=["GET"]),
    Route("/api/documents/{doc_id}", delete_doc, methods=["DELETE"]),
    Route("/api/documents/{doc_id}/chat", chat_with_doc, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=str(FRONTEND_DIR)), name="static"),
    Route("/", serve_spa, methods=["GET"]),
    Route("/{path:path}", serve_spa, methods=["GET"]),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(debug=False, routes=routes, middleware=middleware, lifespan=lifespan)
