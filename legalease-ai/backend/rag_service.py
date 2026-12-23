"""
Retrieval-Augmented Generation (RAG) Engine for LegalEase AI.

Uses:
- LangChain RecursiveCharacterTextSplitter (chunking with page & section metadata)
- Sentence Transformers ('all-MiniLM-L6-v2', offline local cache supported)
- FAISS (when faiss-cpu is installed) OR persisted NumPy cosine vector index
- Strict grounded QA: always cites page numbers & section refs, and explicitly
  tells the user when the document does NOT contain the answer.
"""
from __future__ import annotations

import json
import re
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    RAG_MIN_SCORE,
    RAG_TOP_K,
    VECTOR_DIR,
    get_active_llm_provider,
)
from .legal_analyzer import _simplify_clause_locally

_embed_lock = threading.Lock()
_embed_model = None
_embed_backend_name = "not_loaded"

try:
    import faiss  # type: ignore[import-untyped]
    HAS_FAISS = True
except Exception:
    faiss = None
    HAS_FAISS = False


def get_vector_backend_info() -> Dict[str, Any]:
    return {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_status": _embed_backend_name,
        "vector_store": "FAISS" if HAS_FAISS else "NumPy Cosine Vector Index (persisted .npz)",
    }


def _get_embedding_model():
    global _embed_model, _embed_backend_name
    if _embed_model is not None:
        return _embed_model
    with _embed_lock:
        if _embed_model is not None:
            return _embed_model
        try:
            from sentence_transformers import SentenceTransformer

            # Prefer offline local cache first so startup never stalls without internet
            try:
                _embed_model = SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)
                _embed_backend_name = f"sentence-transformers ({EMBEDDING_MODEL}, local cache)"
            except Exception:
                _embed_model = SentenceTransformer(EMBEDDING_MODEL)
                _embed_backend_name = f"sentence-transformers ({EMBEDDING_MODEL})"
        except Exception:
            _embed_model = False
            _embed_backend_name = "tfidf-fallback"
    return _embed_model


def _embed_texts(texts: List[str]) -> Optional[np.ndarray]:
    model = _get_embedding_model()
    if not model:
        return None
    vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vecs, dtype=np.float32)


def _detect_section_ref(text: str, default_idx: int) -> str:
    m = re.search(r"(?:^|\n)\s*((?:section|clause|article)\s+\d+|\d+[.)]\s+[A-Z][^\n]{2,45})", text, re.IGNORECASE)
    if m:
        raw = m.group(1).strip()
        if re.match(r"^\d+[.)]", raw):
            num = raw.split(".", 1)[0].split(")", 1)[0]
            return f"Section {num}"
        return raw[:45]
    return f"Excerpt {default_idx}"


def chunk_document_pages(document_id: str, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split each page into overlapping RAG chunks preserving page numbers and section refs."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: List[Dict[str, Any]] = []
    idx = 0
    for page in pages:
        page_num = int(page.get("page_number", 1))
        text = (page.get("text") or "").strip()
        if not text:
            continue
        # Also detect section headings cleanly so single clauses remain retrievable
        pieces = splitter.split_text(text)
        for piece in pieces:
            p = piece.strip()
            if len(p) < 20:
                continue
            chunks.append(
                {
                    "id": str(uuid.uuid4()),
                    "document_id": document_id,
                    "chunk_index": idx,
                    "page_number": page_num,
                    "section_ref": _detect_section_ref(p, idx + 1),
                    "content": p,
                }
            )
            idx += 1
    return chunks


def _vector_paths(document_id: str) -> Tuple[Path, Path, Path]:
    return (
        VECTOR_DIR / f"{document_id}.npz",
        VECTOR_DIR / f"{document_id}.faiss",
        VECTOR_DIR / f"{document_id}.meta.json",
    )


def index_document_chunks(document_id: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute embeddings and persist vector index for a document."""
    if not chunks:
        return {"indexed": 0, "backend": "empty"}

    npz_path, faiss_path, meta_path = _vector_paths(document_id)
    texts = [c["content"] for c in chunks]
    vecs = _embed_texts(texts)

    meta_path.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")

    if vecs is not None and len(vecs) > 0:
        if HAS_FAISS:
            index = faiss.IndexFlatIP(vecs.shape[1])
            index.add(vecs)
            faiss.write_index(index, str(faiss_path))
            return {"indexed": len(chunks), "backend": "FAISS + SentenceTransformers"}
        np.savez_compressed(str(npz_path), embeddings=vecs)
        return {"indexed": len(chunks), "backend": "NumPy Cosine Index + SentenceTransformers"}

    return {"indexed": len(chunks), "backend": "lexical-fallback"}


def delete_document_vectors(document_id: str) -> None:
    """Securely remove persisted vector files for a document."""
    for p in _vector_paths(document_id):
        try:
            if p.exists():
                p.unlink()
        except Exception:
            pass


def _lexical_score(query: str, text: str) -> float:
    stop = {"the", "is", "are", "a", "an", "of", "to", "in", "for", "and", "or", "on", "this", "that", "what", "can", "i", "my", "there", "any", "it"}
    q_words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in stop and len(w) > 1]
    if not q_words:
        return 0.0
    t_lower = text.lower()
    hits = sum(1 for w in q_words if w in t_lower)
    return hits / len(q_words)


def retrieve_relevant_chunks(document_id: str, query: str, top_k: int = RAG_TOP_K) -> List[Dict[str, Any]]:
    """Retrieve the most relevant chunks from the document's vector store."""
    npz_path, faiss_path, meta_path = _vector_paths(document_id)
    if not meta_path.exists():
        return []

    chunks: List[Dict[str, Any]] = json.loads(meta_path.read_text(encoding="utf-8"))
    if not chunks:
        return []

    q_vec = _embed_texts([query])
    scored: List[Tuple[float, Dict[str, Any]]] = []

    if q_vec is not None and HAS_FAISS and faiss_path.exists():
        index = faiss.read_index(str(faiss_path))
        k = min(top_k, len(chunks))
        scores, idxs = index.search(q_vec, k)
        for score, idx in zip(scores[0], idxs[0]):
            if 0 <= idx < len(chunks):
                lex = _lexical_score(query, chunks[idx]["content"])
                combined = float(score) * 0.85 + lex * 0.15
                scored.append((combined, chunks[idx]))
    elif q_vec is not None and npz_path.exists():
        data = np.load(str(npz_path))
        embeddings = data["embeddings"]
        sims = embeddings @ q_vec[0]
        for idx, sim in enumerate(sims):
            lex = _lexical_score(query, chunks[idx]["content"])
            combined = float(sim) * 0.85 + lex * 0.15
            scored.append((combined, chunks[idx]))
    else:
        for ch in chunks:
            scored.append((_lexical_score(query, ch["content"]), ch))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, ch in scored[:top_k]:
        results.append(
            {
                "id": ch["id"],
                "page_number": ch["page_number"],
                "section_ref": ch["section_ref"],
                "content": ch["content"],
                "score": round(score, 4),
            }
        )
    return results


def _has_topic_overlap(query: str, chunks: List[Dict[str, Any]]) -> bool:
    """Guard against answering out-of-scope questions that share weak generic similarity."""
    if not chunks:
        return False
    top_score = chunks[0]["score"]
    if top_score < RAG_MIN_SCORE:
        return False

    # Check common out-of-scope keyword mismatches vs retrieved text
    joined = " ".join(c["content"].lower() for c in chunks)
    q_low = query.lower()

    # Check if user asks about a specific topic not present in the document
    specific_topics = [
        "pet", "dog", "cat", "parking", "wifi", "internet", "swimming pool", "gym",
        "insurance", "capital", "weather", "stock", "crypto", "recipe", "visa",
        "passport", "medical", "maternity", "bonus", "equity", "shares", "commission",
    ]
    for topic in specific_topics:
        if topic in q_low and topic not in joined:
            return False

    # If semantic score is modest and zero meaningful query keywords appear, treat as ungrounded
    lex_max = max(_lexical_score(query, c["content"]) for c in chunks)
    if top_score < 0.36 and lex_max == 0.0:
        return False
    return True


def _format_citations(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "page_number": c["page_number"],
            "section_ref": c["section_ref"],
            "score": c["score"],
            "excerpt": c["content"][:220].strip() + ("..." if len(c["content"]) > 220 else ""),
        }
        for c in chunks
    ]


def _answer_with_llm(question: str, chunks: List[Dict[str, Any]], language: str = "en") -> str:
    context = "\n\n".join(
        f"[Page {c['page_number']} | {c['section_ref']}]\n{c['content']}" for c in chunks
    )
    system_prompt = (
        "You are LegalEase AI, a grounded legal document assistant. "
        "Answer ONLY using the provided document excerpts. "
        "Include inline references like (Page 1, Section 2) for every key point. "
        "If the excerpts do NOT contain the answer, clearly say: "
        "'The uploaded document does not explicitly contain information to answer this question.' "
        "Never invent clauses or offer professional legal advice. Write in simple, everyday language."
    )
    user_prompt = f"Language requested: {language}\n\nDocument Excerpts:\n{context}\n\nUser Question: {question}"

    if OPENAI_API_KEY or OPENROUTER_API_KEY:
        is_or = not OPENAI_API_KEY and bool(OPENROUTER_API_KEY)
        url = "https://openrouter.ai/api/v1/chat/completions" if is_or else "https://api.openai.com/v1/chat/completions"
        key = OPENROUTER_API_KEY if is_or else OPENAI_API_KEY
        model = OPENROUTER_MODEL if is_or else OPENAI_MODEL
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()

    if GEMINI_API_KEY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(
                url,
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.1},
                },
            )
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    raise RuntimeError("No LLM API key configured.")


def _answer_locally_grounded(question: str, chunks: List[Dict[str, Any]], analysis: Dict[str, Any]) -> str:
    """
    Generate an honest, document-grounded answer directly from the retrieved RAG chunks
    when no LLM API key is configured.
    """
    q_low = question.lower()
    top = chunks[:2]

    if any(p in q_low for p in ("what does this agreement mean", "what is this document", "overall meaning", "summarize")):
        return (
            f"Based on the uploaded document, {analysis.get('document_overview', '')}\n\n"
            f"Most relevant section ({top[0]['section_ref']}, Page {top[0]['page_number']}):\n"
            f"{_simplify_clause_locally(top[0]['content'])}"
        )

    if any(p in q_low for p in ("hidden charge", "extra fee", "penalty", "charges", "late fee")):
        penalties = analysis.get("penalties", [])
        payments = analysis.get("payment_conditions", [])
        if penalties or payments:
            lines = ["Here is what the uploaded document explicitly states about fees, payments, or penalties:"]
            for item in (penalties + payments)[:4]:
                lines.append(f"- {item['title']} ({item['reference']}): {item['explanation']}")
            lines.append("\nIf a charge is not listed above, it is not stated in the extracted text.")
            return "\n".join(lines)

    # Default: extract the most relevant sentences from top retrieved chunks & simplify them
    parts = ["Based strictly on the uploaded document, here is what I found:\n"]
    for c in top:
        simple = _simplify_clause_locally(c["content"])
        parts.append(f"**{c['section_ref']} (Page {c['page_number']})**\n{simple}")

    parts.append(
        "\n_Note: Answered via local RAG retrieval (SentenceTransformers vector search). "
        "Configure an LLM API key in .env for more conversational answers._"
    )
    return "\n\n".join(parts)


def answer_document_question(
    document: Dict[str, Any],
    question: str,
    language: str = "en",
) -> Dict[str, Any]:
    """Run full RAG retrieval + grounded answer generation."""
    doc_id = document["id"]
    chunks = retrieve_relevant_chunks(doc_id, question, top_k=RAG_TOP_K)

    if not _has_topic_overlap(question, chunks):
        return {
            "answer": (
                "The uploaded document does not appear to contain information to answer this question. "
                "To avoid inventing legal terms, I can only answer based on text extracted from your document. "
                "Please double-check the original document or consult a qualified lawyer if you are looking for "
                "something not covered here."
            ),
            "citations": _format_citations(chunks[:1]) if chunks and chunks[0]["score"] >= 0.18 else [],
            "grounded": False,
            "mode": "local_demo" if get_active_llm_provider() == "demo" else "llm",
        }

    provider = get_active_llm_provider()
    citations = _format_citations(chunks[:3])
    if provider != "demo":
        try:
            answer = _answer_with_llm(question, chunks[:3], language=language)
            return {
                "answer": answer,
                "citations": citations,
                "grounded": True,
                "mode": "llm",
            }
        except Exception:
            pass

    answer = _answer_locally_grounded(question, chunks, document.get("analysis", {}))
    return {
        "answer": answer,
        "citations": citations,
        "grounded": True,
        "mode": "local_demo",
    }
