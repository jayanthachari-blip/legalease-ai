"""
Generates realistic sample legal documents (PDF and scanned-style PNG) in sample_docs/
so users can test LegalEase AI immediately with real OCR/PDF extraction and RAG.
"""
from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Dict

from PIL import Image, ImageDraw, ImageFont

from .config import SAMPLE_DIR
from .pdf_report import _pdf_escape

SAMPLE_LEASE_TEXT_PAGES = [
    (
        "RESIDENTIAL LEASE AGREEMENT\n\n"
        "This Residential Lease Agreement (\"Agreement\") is entered into on January 1, 2026, "
        "by and between Aarav Mehta (\"Lessor\" / Landlord) and Priya Sharma (\"Lessee\" / Tenant), "
        "for the residential premises located at Flat 4B, Maple Residency, Indiranagar, Bengaluru 560038.\n\n"
        "1. Term and Renewal\n"
        "The initial term of this lease shall be eleven (11) months, commencing on January 15, 2026, "
        "and terminating on December 14, 2026. The Agreement may be renewed upon mutual written consent "
        "at least thirty (30) days prior to expiration, subject to an annual rent escalation of 5%.\n\n"
        "2. Rent and Security Deposit\n"
        "The Lessee shall pay a monthly rent of INR 32,000 on or before the 5th day of each calendar month. "
        "A refundable security deposit of INR 1,50,000 shall be paid prior to handover of possession. "
        "Late payment of rent beyond five (5) calendar days from the due date shall incur a late penalty fee "
        "of INR 500 per day until paid in full.\n\n"
        "3. Indemnification and Liability\n"
        "The Lessee shall indemnify and hold harmless the Lessor against any claims, damages, liabilities, "
        "or expenses arising from the use of the premises by the Lessee, occupants, or invited guests, "
        "except where caused by the gross negligence or structural defects attributable to the Lessor."
    ),
    (
        "4. Maintenance, Alterations, and Subletting\n"
        "The Lessee shall maintain the premises in good and habitable condition and bear routine minor repair "
        "costs up to INR 2,500 per incident. Major structural and plumbing repairs shall remain the Lessor's "
        "responsibility. The Lessee shall not sublet, assign, or transfer possession of the premises to any "
        "third party without the prior written consent of the Lessor.\n\n"
        "5. Termination and Lock-in Period\n"
        "A mandatory lock-in period of six (6) months applies from the commencement date. Either party may "
        "terminate this Agreement after the lock-in period by providing sixty (60) days' prior written notice. "
        "In the event of early termination by the Lessee during the lock-in period, the Lessee shall forfeit "
        "two (2) months' rent as liquidated damages.\n\n"
        "6. Default, Breach, and Eviction\n"
        "Failure to pay rent for two (2) consecutive months or material breach of any covenant herein entitles "
        "the Lessor to issue a fifteen (15) day cure notice. If the breach remains uncured, the Lessor may "
        "terminate this Agreement and deduct unpaid dues, penalties, and documented property damages from the "
        "security deposit before returning any balance within thirty (30) days of vacating.\n\n"
        "7. Governing Law and Dispute Resolution\n"
        "This Agreement shall be governed by the laws of India. Any dispute arising hereunder shall first be "
        "attempted to be resolved amicably, failing which it shall be referred to binding arbitration in "
        "Bengaluru pursuant to the Arbitration and Conciliation Act, 1996. Each party waives the right to "
        "seek punitive damages except where prohibited by law."
    ),
]


def _build_text_pdf(pages: list[str], output_path: Path) -> None:
    """Create a clean text-layer PDF file containing the provided pages."""
    objects: list[bytes] = []

    def add_obj(data: bytes) -> int:
        objects.append(data)
        return len(objects)

    f1 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_id = add_obj(b"")
    page_ids: list[int] = []

    for page_idx, text in enumerate(pages, start=1):
        cmds = ["BT /F1 10 Tf 0.1 0.1 0.1 rg"]
        y = 780
        for para in text.split("\n"):
            p = para.strip()
            if not p:
                y -= 10
                continue
            is_heading = p.isupper() or (len(p) < 60 and p[0].isdigit() and "." in p[:3])
            font = "/F2" if is_heading else "/F1"
            size = 13 if p.isupper() else (11 if is_heading else 9.8)
            for line in textwrap.wrap(p, width=82):
                cmds.append(f"1 0 0 1 52 {y} Tm {font} {size} Tf ({_pdf_escape(line)}) Tj")
                y -= size + 5
        cmds.append(f"1 0 0 1 52 36 Tm /F1 8 Tf (Sample Residential Lease Agreement - Page {page_idx} of {len(pages)}) Tj ET")
        stream = "\n".join(cmds).encode("latin-1", errors="replace")
        cid = add_obj(f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream")
        pid = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {cid} 0 R >>".encode("ascii")
        )
        page_ids.append(pid)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii"))

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{i} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    output_path.write_bytes(bytes(buf))


def _build_sample_png(text: str, output_path: Path) -> None:
    """Render a crisp document image suitable for OCR testing."""
    img = Image.new("RGB", (1200, 1550), color=(252, 250, 245))
    draw = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 30)
        head_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22)
        body_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    except Exception:
        title_font = ImageFont.load_default()
        head_font = title_font
        body_font = title_font

    y = 70
    for para in text.split("\n"):
        p = para.strip()
        if not p:
            y += 18
            continue
        is_title = p.isupper()
        is_head = (len(p) < 60 and p[0].isdigit() and "." in p[:3])
        font = title_font if is_title else (head_font if is_head else body_font)
        wrap_w = 50 if is_title else (64 if is_head else 78)
        for line in textwrap.wrap(p, width=wrap_w):
            draw.text((80, y), line, fill=(20, 24, 32), font=font)
            y += 42 if is_title else (32 if is_head else 28)
    img.save(output_path, format="PNG")


def ensure_sample_documents() -> Dict[str, Path]:
    pdf_path = SAMPLE_DIR / "sample_residential_lease.pdf"
    png_path = SAMPLE_DIR / "sample_lease_photo.png"
    if not pdf_path.exists():
        _build_text_pdf(SAMPLE_LEASE_TEXT_PAGES, pdf_path)
    if not png_path.exists():
        _build_sample_png(SAMPLE_LEASE_TEXT_PAGES[0], png_path)
    return {"pdf": pdf_path, "png": png_path}
