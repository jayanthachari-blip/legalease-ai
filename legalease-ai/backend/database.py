"""
SQLite persistence layer for LegalEase AI.
Stores users, uploaded document metadata, extracted text, analysis JSON,
document chunks, and chat messages with cascading deletion.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .config import DB_PATH

_lock = threading.RLock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with _lock:
        conn = get_conn()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    original_filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    page_count INTEGER NOT NULL DEFAULT 1,
                    language TEXT NOT NULL DEFAULT 'en',
                    ocr_engine TEXT NOT NULL,
                    ocr_confidence REAL,
                    extracted_text TEXT NOT NULL,
                    pages_json TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    analysis_mode TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'analyzed',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS document_chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    page_number INTEGER NOT NULL,
                    section_ref TEXT NOT NULL,
                    content TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    citations_json TEXT NOT NULL DEFAULT '[]',
                    grounded INTEGER NOT NULL DEFAULT 1,
                    mode TEXT NOT NULL DEFAULT 'demo',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_docs_user ON documents(user_id);
                CREATE INDEX IF NOT EXISTS idx_docs_created ON documents(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
                CREATE INDEX IF NOT EXISTS idx_chat_doc ON chat_messages(document_id, created_at);
                """
            )
            conn.commit()
        finally:
            conn.close()


# ---------------- Users ----------------

def create_user(user_id: str, name: str, email: str, password_hash: str) -> Dict[str, Any]:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO users (id, name, email, password_hash, preferred_language, created_at)
                VALUES (?, ?, ?, ?, 'en', ?)
                """,
                (user_id, name, email.lower().strip(), password_hash, now),
            )
            conn.commit()
            return {"id": user_id, "name": name, "email": email.lower().strip(), "preferred_language": "en", "created_at": now}
        finally:
            conn.close()


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT id, name, email, preferred_language, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


# ---------------- Documents ----------------

def save_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO documents (
                    id, user_id, original_filename, stored_filename, file_type, mime_type,
                    file_size, page_count, language, ocr_engine, ocr_confidence,
                    extracted_text, pages_json, analysis_json, analysis_mode, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["id"],
                    doc.get("user_id"),
                    doc["original_filename"],
                    doc["stored_filename"],
                    doc["file_type"],
                    doc["mime_type"],
                    doc["file_size"],
                    doc.get("page_count", 1),
                    doc.get("language", "en"),
                    doc.get("ocr_engine", "unknown"),
                    doc.get("ocr_confidence"),
                    doc["extracted_text"],
                    json.dumps(doc.get("pages", []), ensure_ascii=False),
                    json.dumps(doc.get("analysis", {}), ensure_ascii=False),
                    doc.get("analysis_mode", "demo"),
                    doc.get("status", "analyzed"),
                    now,
                ),
            )
            conn.commit()
            return get_document(doc["id"])  # type: ignore[return-value]
        finally:
            conn.close()


def _deserialize_doc(row: sqlite3.Row, include_full: bool = True) -> Dict[str, Any]:
    d = dict(row)
    analysis = json.loads(d.pop("analysis_json", "{}") or "{}")
    pages = json.loads(d.pop("pages_json", "[]") or "[]")
    if include_full:
        d["analysis"] = analysis
        d["pages"] = pages
    else:
        d.pop("extracted_text", None)
        d["summary"] = analysis.get("document_overview", "")[:220]
        d["document_type"] = analysis.get("document_type", "Legal Document")
        d["risk_level"] = analysis.get("overall_risk_level", "Moderate")
        d["key_term_count"] = len(analysis.get("legal_terms", []))
        d["clause_count"] = len(analysis.get("clauses", []))
    return d


def get_document(doc_id: str) -> Optional[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
            return _deserialize_doc(row, include_full=True) if row else None
        finally:
            conn.close()


def list_documents(user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            if user_id:
                rows = conn.execute(
                    "SELECT * FROM documents WHERE user_id = ? OR user_id IS NULL ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM documents ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [_deserialize_doc(r, include_full=False) for r in rows]
        finally:
            conn.close()


def delete_document_record(doc_id: str) -> Optional[str]:
    """Delete document record and return its stored_filename for secure disk removal."""
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute("SELECT stored_filename FROM documents WHERE id = ?", (doc_id,)).fetchone()
            if not row:
                return None
            stored_filename = row["stored_filename"]
            conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.commit()
            return stored_filename
        finally:
            conn.close()


# ---------------- Chunks ----------------

def save_chunks(document_id: str, chunks: List[Dict[str, Any]]) -> None:
    with _lock:
        conn = get_conn()
        try:
            conn.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
            conn.executemany(
                """
                INSERT INTO document_chunks (id, document_id, chunk_index, page_number, section_ref, content)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        c["id"],
                        document_id,
                        c["chunk_index"],
                        c["page_number"],
                        c["section_ref"],
                        c["content"],
                    )
                    for c in chunks
                ],
            )
            conn.commit()
        finally:
            conn.close()


def get_chunks(document_id: str) -> List[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index ASC",
                (document_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


# ---------------- Chat ----------------

def save_chat_message(
    msg_id: str,
    document_id: str,
    role: str,
    content: str,
    citations: Optional[List[Dict[str, Any]]] = None,
    grounded: bool = True,
    mode: str = "demo",
) -> Dict[str, Any]:
    now = _utc_now()
    citations = citations or []
    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO chat_messages (id, document_id, role, content, citations_json, grounded, mode, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    msg_id,
                    document_id,
                    role,
                    content,
                    json.dumps(citations, ensure_ascii=False),
                    1 if grounded else 0,
                    mode,
                    now,
                ),
            )
            conn.commit()
            return {
                "id": msg_id,
                "document_id": document_id,
                "role": role,
                "content": content,
                "citations": citations,
                "grounded": grounded,
                "mode": mode,
                "created_at": now,
            }
        finally:
            conn.close()


def get_chat_messages(document_id: str) -> List[Dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE document_id = ? ORDER BY created_at ASC",
                (document_id,),
            ).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["citations"] = json.loads(d.pop("citations_json", "[]") or "[]")
                d["grounded"] = bool(d.get("grounded", 1))
                result.append(d)
            return result
        finally:
            conn.close()
