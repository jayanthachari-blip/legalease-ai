"""
Downloadable PDF report generator for LegalEase AI.
Generates a crisp, valid PDF-1.4 document with navy/gold header bars, wrapped
plain-language sections, highlighted legal terms, risk badges, and the mandatory
disclaimer — using zero external dependencies (uses ReportLab if available).
"""
from __future__ import annotations

import textwrap
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from .config import LEGAL_DISCLAIMER


def _pdf_escape(text: str) -> str:
    """Sanitize Unicode punctuation to WinAnsi/ASCII-safe text and escape PDF string literals."""
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "--",
        "\u2022": "*",
        "\u20b9": "INR ",
        "\u00a0": " ",
        "\t": "    ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class _SimplePDFBuilder:
    """Minimal, spec-compliant PDF-1.4 multi-page writer with Helvetica Type1 fonts."""

    PAGE_W = 595.28  # A4 width (pt)
    PAGE_H = 841.89  # A4 height (pt)
    MARGIN_X = 48
    CONTENT_W = 595.28 - 96

    def __init__(self) -> None:
        self.pages: List[List[str]] = []
        self.y = 0.0
        self.new_page()

    def new_page(self) -> None:
        cmds: List[str] = []
        # Soft cream page background
        cmds.append("0.985 0.976 0.953 rg 0 0 595.28 841.89 re f")
        # Thin gold top stripe
        cmds.append("0.773 0.608 0.220 rg 0 835 595.28 7 re f")
        self.pages.append(cmds)
        self.y = self.PAGE_H - 54

    def _cur(self) -> List[str]:
        return self.pages[-1]

    def ensure_space(self, needed: float) -> None:
        if self.y - needed < 56:
            self.new_page()

    def draw_header_banner(self, title: str, subtitle: str, meta_line: str) -> None:
        banner_h = 84
        y_bottom = self.y - banner_h
        # Navy rectangle
        self._cur().append(f"0.059 0.129 0.216 rg {self.MARGIN_X - 8} {y_bottom:.1f} {self.CONTENT_W + 16:.1f} {banner_h} re f")
        # Gold accent bar under header
        self._cur().append(f"0.773 0.608 0.220 rg {self.MARGIN_X - 8} {y_bottom:.1f} {self.CONTENT_W + 16:.1f} 3.5 re f")
        # Text
        self._cur().append(f"BT /F2 20 Tf 1 1 1 rg {self.MARGIN_X + 8} {y_bottom + 52:.1f} Td ({_pdf_escape(title)}) Tj ET")
        self._cur().append(f"BT /F1 10.5 Tf 0.92 0.87 0.72 rg {self.MARGIN_X + 8} {y_bottom + 33:.1f} Td ({_pdf_escape(subtitle)}) Tj ET")
        self._cur().append(f"BT /F1 8.5 Tf 0.78 0.83 0.89 rg {self.MARGIN_X + 8} {y_bottom + 15:.1f} Td ({_pdf_escape(meta_line)}) Tj ET")
        self.y = y_bottom - 20

    def add_section_heading(self, title: str) -> None:
        self.ensure_space(36)
        self._cur().append(f"BT /F2 12.5 Tf 0.059 0.129 0.216 rg {self.MARGIN_X} {self.y:.1f} Td ({_pdf_escape(title)}) Tj ET")
        self.y -= 6
        self._cur().append(f"0.773 0.608 0.220 RG 1.2 w {self.MARGIN_X} {self.y:.1f} m {self.MARGIN_X + self.CONTENT_W} {self.y:.1f} l S")
        self.y -= 15

    def add_wrapped_text(
        self,
        text: str,
        size: float = 9.5,
        bold: bool = False,
        color: Tuple[float, float, float] = (0.16, 0.20, 0.26),
        indent: float = 0.0,
        leading: float = 13.5,
    ) -> None:
        font = "/F2" if bold else "/F1"
        max_chars = max(28, int((self.CONTENT_W - indent) / (size * 0.50)))
        r, g, b = color
        for raw_para in (text or "").splitlines():
            para = raw_para.strip()
            if not para:
                self.y -= leading * 0.55
                continue
            for line in textwrap.wrap(para, width=max_chars, break_long_words=True):
                self.ensure_space(leading + 2)
                self._cur().append(
                    f"BT {font} {size} Tf {r:.3f} {g:.3f} {b:.3f} rg {self.MARGIN_X + indent:.1f} {self.y:.1f} Td ({_pdf_escape(line)}) Tj ET"
                )
                self.y -= leading
        self.y -= 3

    def add_bullet(self, title: str, detail: str = "", badge: str = "") -> None:
        prefix = f"[{badge}] " if badge else ""
        line = f"* {prefix}{title}"
        if detail:
            line += f": {detail}"
        self.add_wrapped_text(line, size=9.2, indent=10, leading=13.0)

    def add_callout_box(self, title: str, body: str) -> None:
        lines = textwrap.wrap(body, width=82)
        box_h = 28 + len(lines) * 12.2
        self.ensure_space(box_h + 12)
        y_bottom = self.y - box_h
        self._cur().append(f"0.95 0.93 0.87 rg {self.MARGIN_X} {y_bottom:.1f} {self.CONTENT_W} {box_h:.1f} re f")
        self._cur().append(f"0.773 0.608 0.220 rg {self.MARGIN_X} {y_bottom:.1f} 3.5 {box_h:.1f} re f")
        self._cur().append(f"BT /F2 9.5 Tf 0.059 0.129 0.216 rg {self.MARGIN_X + 12} {self.y - 16:.1f} Td ({_pdf_escape(title)}) Tj ET")
        cy = self.y - 30
        for ln in lines:
            self._cur().append(f"BT /F1 8.5 Tf 0.25 0.28 0.33 rg {self.MARGIN_X + 12} {cy:.1f} Td ({_pdf_escape(ln)}) Tj ET")
            cy -= 12.2
        self.y = y_bottom - 14

    def build_bytes(self) -> bytes:
        total_pages = len(self.pages)
        # Stamp footer on every page
        for idx, cmds in enumerate(self.pages, start=1):
            cmds.append(f"0.82 0.80 0.74 RG 0.6 w {self.MARGIN_X} 40 m {self.MARGIN_X + self.CONTENT_W} 40 l S")
            footer_left = "LegalEase AI  |  Simplified Explanation Report (Informational Only)"
            footer_right = f"Page {idx} of {total_pages}"
            cmds.append(f"BT /F1 7.8 Tf 0.42 0.45 0.50 rg {self.MARGIN_X} 28 Td ({_pdf_escape(footer_left)}) Tj ET")
            cmds.append(f"BT /F1 7.8 Tf 0.42 0.45 0.50 rg {self.MARGIN_X + self.CONTENT_W - 55} 28 Td ({_pdf_escape(footer_right)}) Tj ET")

        objects: List[bytes] = []

        def add_obj(data: bytes) -> int:
            objects.append(data)
            return len(objects)

        font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

        page_ids: List[int] = []
        pages_placeholder_id = add_obj(b"")  # replaced later

        for cmds in self.pages:
            stream = "\n".join(cmds).encode("latin-1", errors="replace")
            content_id = add_obj(
                f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream"
            )
            page_id = add_obj(
                (
                    f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
                    f"/MediaBox [0 0 {self.PAGE_W:.2f} {self.PAGE_H:.2f}] "
                    f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                    f"/Contents {content_id} 0 R >>"
                ).encode("ascii")
            )
            page_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[pages_placeholder_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
        catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R >>".encode("ascii"))

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
                f"startxref\n{xref_pos}\n%%EOF\n"
            ).encode("ascii")
        )
        return bytes(out)


def generate_analysis_pdf(document: Dict[str, Any]) -> bytes:
    """Build a professionally formatted PDF report for an analyzed document."""
    analysis = document.get("analysis", {})
    filename = document.get("original_filename", "document")
    mode = document.get("analysis_mode", "local_demo")
    mode_label = "LLM-Powered Analysis" if mode == "llm" else "Local Demo Mode Analysis"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    pdf = _SimplePDFBuilder()
    pdf.draw_header_banner(
        title="LegalEase AI",
        subtitle=f"Plain-Language Analysis: {filename}",
        meta_line=f"Document Type: {analysis.get('document_type', 'Legal Document')}  |  Mode: {mode_label}  |  Engine: {analysis.get('engine_version', '2.2')}  |  Generated: {ts}",
    )

    pdf.add_callout_box("IMPORTANT LEGAL DISCLAIMER", LEGAL_DISCLAIMER)

    # Overview
    pdf.add_section_heading("1. Document Overview")
    pdf.add_wrapped_text(analysis.get("document_overview", "No overview available."))
    v_sum = analysis.get("verification_summary", {})
    v_text = (
        f"  |  Verified: {v_sum.get('verified_clauses', 0)}/{v_sum.get('total_clauses', 0)} clauses"
        if v_sum
        else ""
    )
    pdf.add_wrapped_text(
        f"Overall Risk Indicator: {analysis.get('overall_risk_level', 'Moderate')}  |  "
        f"Pages: {document.get('page_count', 1)}  |  OCR Engine: {document.get('ocr_engine', 'Unknown')}{v_text}",
        size=8.8,
        bold=True,
        color=(0.059, 0.129, 0.216),
    )

    doc_notices = analysis.get("document_notices", [])
    if doc_notices:
        pdf.add_callout_box("DOCUMENT NOTICE FOUND IN SOURCE FILE", " | ".join(doc_notices[:3]))

    # Simple Clauses with Verification, Responsible Parties, Document Facts vs AI Interpretation
    clauses = analysis.get("clauses", [])
    if clauses:
        pdf.add_section_heading("2. Clause-by-Clause Plain-English Translation & Verification")
        for c in clauses[:30]:
            page_label = c.get("page_range") or c.get("page_number", 1)
            ver = c.get("verification") or {}
            ver_badge = (
                f" [VERIFIED {ver.get('passed_count', 4)}/{ver.get('total_checks', 4)}]"
                if ver.get("status") == "verified"
                else (f" [REVIEW {ver.get('passed_count', 0)}/{ver.get('total_checks', 4)}]" if ver else "")
            )
            heading = f"{c.get('section_ref', 'Clause')} -- {c.get('title', 'Legal Provision')} (Page {page_label}){ver_badge}"
            pdf.add_wrapped_text(heading, size=9.8, bold=True, color=(0.059, 0.129, 0.216))

            resp = c.get("responsible_parties", [])
            if resp:
                pdf.add_wrapped_text(
                    "Responsible / Affected Party: " + "; ".join(resp),
                    size=8.4,
                    bold=True,
                    color=(0.48, 0.34, 0.08),
                    indent=8,
                    leading=11.4,
                )

            pdf.add_wrapped_text(
                "Original Clause (Verbatim): " + c.get("original_text", ""),
                size=8.0,
                color=(0.35, 0.38, 0.43),
                indent=8,
                leading=11.0,
            )

            facts = c.get("factual_elements", [])
            if facts:
                pdf.add_wrapped_text(
                    "Document Facts (Verbatim): " + " | ".join(facts[:8]),
                    size=8.0,
                    color=(0.09, 0.20, 0.34),
                    indent=8,
                    leading=11.2,
                )

            pdf.add_wrapped_text(
                "Plain-English Explanation (AI Interpretation): " + c.get("simple_explanation", ""),
                size=9.0,
                color=(0.07, 0.23, 0.15),
                indent=8,
                leading=12.4,
            )

            dists = c.get("legal_distinctions", [])
            for d in dists[:3]:
                pdf.add_wrapped_text(
                    f"Legal Distinction ({d.get('term', '')}): {d.get('distinction', '')}",
                    size=8.1,
                    color=(0.42, 0.22, 0.06),
                    indent=14,
                    leading=11.2,
                )

            if ver.get("checks"):
                failed = [ch["label"] + ": " + ch["note"] for ch in ver["checks"] if not ch.get("passed")]
                if failed:
                    pdf.add_wrapped_text(
                        "Verification Review Notes: " + " ; ".join(failed),
                        size=8.0,
                        color=(0.60, 0.12, 0.12),
                        indent=8,
                        leading=11.0,
                    )
                else:
                    pdf.add_wrapped_text(
                        f"Verification: Passed all {ver.get('total_checks', 5)} checks (source support, conditions preserved, party identified, no obligation reversal, not copied/generic).",
                        size=7.9,
                        color=(0.10, 0.42, 0.24),
                        indent=8,
                        leading=10.8,
                    )
            pdf.y -= 6

    sig_text = analysis.get("signatures_section", "")
    if sig_text:
        pdf.add_wrapped_text("Signature Block (Verbatim): " + sig_text, size=8.4, color=(0.30, 0.33, 0.38))

    # Structured insights
    sections = [
        ("3. Important Points", analysis.get("important_points", [])),
        ("4. Your Responsibilities & Obligations", analysis.get("responsibilities", [])),
        ("5. Payment Conditions & Financial Obligations", analysis.get("payment_conditions", [])),
        ("6. Penalties & Consequences", analysis.get("penalties", [])),
        ("7. Potential Risks to Watch", analysis.get("potential_risks", [])),
        ("8. Important Dates & Deadlines", analysis.get("important_dates", [])),
    ]
    for title, items in sections:
        if not items:
            continue
        pdf.add_section_heading(title)
        for item in items:
            if isinstance(item, dict):
                label = item.get("title") or item.get("summary") or item.get("label") or ""
                detail = item.get("explanation") or item.get("detail") or ""
                ref = item.get("reference") or ""
                severity = item.get("severity") or ""
                badge = f"{severity.upper()} | {ref}".strip(" |")
                pdf.add_bullet(label, detail, badge)
            else:
                pdf.add_bullet(str(item))

    # Legal glossary
    terms = analysis.get("legal_terms", [])
    if terms:
        pdf.add_section_heading("9. Legal Terms Explained")
        for t in terms[:25]:
            pdf.add_bullet(t.get("term", ""), t.get("plain_definition", ""))

    # Uncertainty notes
    notes = analysis.get("uncertainties", [])
    if notes:
        pdf.add_section_heading("10. Uncertainties & Verification Notes")
        for n in notes:
            pdf.add_bullet(str(n))

    return pdf.build_bytes()
