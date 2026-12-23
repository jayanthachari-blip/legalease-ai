"""
OCR & Document Text Extraction Service for LegalEase AI.

Extraction hierarchy:
1. PDF files: Extracts native text layer page-by-page using pypdf.
   For scanned PDFs with empty text layers, clearly reports OCR requirement.
2. Images (JPG, PNG, WEBP, BMP, TIFF):
   a. Vision LLM OCR (when OPENAI_API_KEY, OPENROUTER_API_KEY, or GEMINI_API_KEY is configured).
   b. Tesseract OCR via pytesseract (when Tesseract binary is installed).
   c. Windows built-in WinRT OCR (Windows 10/11 native, offline, zero install).
   d. If no OCR engine is available, raises a clear, actionable OCRError (never invents fake text).
"""
from __future__ import annotations

import base64
import io
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from pypdf import PdfReader

from .config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_VISION_MODEL,
    OPENROUTER_API_KEY,
    OPENROUTER_VISION_MODEL,
    TESSERACT_CMD,
)


class OCRError(Exception):
    """Raised when a document cannot be read or no OCR engine is available."""

    def __init__(self, message: str, code: str = "ocr_failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


def get_ocr_capabilities() -> Dict[str, Any]:
    """Inspect available OCR backends without failing."""
    tesseract_path = _find_tesseract()
    vision_available = bool(OPENAI_API_KEY or OPENROUTER_API_KEY or GEMINI_API_KEY)
    winrt_available = os.name == "nt" and shutil.which("powershell") is not None
    return {
        "pdf_text": True,
        "vision_llm": vision_available,
        "vision_provider": (
            "openai" if OPENAI_API_KEY else "openrouter" if OPENROUTER_API_KEY else "gemini" if GEMINI_API_KEY else None
        ),
        "tesseract": bool(tesseract_path),
        "tesseract_path": tesseract_path,
        "windows_ocr": winrt_available,
    }


def _find_tesseract() -> Optional[str]:
    if TESSERACT_CMD and Path(TESSERACT_CMD).exists():
        return TESSERACT_CMD
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def _assess_image_quality(img: Image.Image) -> Dict[str, Any]:
    """Detect blank, extremely small, or excessively dark/bright unreadable images."""
    width, height = img.size
    if width < 120 or height < 120:
        raise OCRError(
            "Image resolution is too low to read legal text reliably. Please upload a clearer, higher-resolution photo (at least 300x300 px).",
            code="low_resolution",
            details={"width": width, "height": height},
        )
    gray = np.asarray(img.convert("L"), dtype=np.float32)
    mean_brightness = float(gray.mean())
    std_contrast = float(gray.std())
    if std_contrast < 6.0:
        raise OCRError(
            "The uploaded image appears blank or nearly uniform with no readable text. Please check the photo and try again.",
            code="blank_image",
            details={"mean_brightness": round(mean_brightness, 1), "contrast": round(std_contrast, 1)},
        )
    # Laplacian-like edge energy estimate for blur detection
    if gray.shape[0] > 4 and gray.shape[1] > 4:
        gx = np.abs(np.diff(gray, axis=1))
        gy = np.abs(np.diff(gray, axis=0))
        sharpness = float((gx.mean() + gy.mean()) / 2.0)
    else:
        sharpness = 10.0

    warnings: List[str] = []
    if mean_brightness < 45:
        warnings.append("Image appears very dark; OCR accuracy may be reduced.")
    elif mean_brightness > 248:
        warnings.append("Image appears overexposed; faint text may be missed.")
    if sharpness < 3.0:
        warnings.append("Image appears slightly blurry; please verify extracted wording carefully.")

    return {
        "width": width,
        "height": height,
        "brightness": round(mean_brightness, 1),
        "contrast": round(std_contrast, 1),
        "sharpness": round(sharpness, 2),
        "warnings": warnings,
    }


def _preprocess_image_for_ocr(img: Image.Image) -> Image.Image:
    """Enhance document photo contrast, orientation, and sharpness for OCR."""
    img = ImageOps.exif_transpose(img)
    rgb = img.convert("RGB")
    w, h = rgb.size
    if max(w, h) < 1400:
        scale = min(2.0, 1400.0 / max(w, h))
        rgb = rgb.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    gray = rgb.convert("L")
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Sharpness(gray).enhance(1.5)
    gray = gray.filter(ImageFilter.MedianFilter(size=3))
    return gray


def _extract_pdf_text(file_path: Path) -> Dict[str, Any]:
    """Extract text from PDF page by page with pypdf."""
    try:
        reader = PdfReader(str(file_path))
    except Exception as exc:
        raise OCRError(f"Could not open the PDF file. It may be corrupted or password-protected. ({exc})", code="invalid_pdf")

    if reader.is_encrypted:
        raise OCRError(
            "This PDF is password-protected. Please upload an unlocked copy so LegalEase AI can read it.",
            code="encrypted_pdf",
        )

    pages: List[Dict[str, Any]] = []
    total_chars = 0
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        total_chars += len(text)
        pages.append({"page_number": idx, "text": text})

    if total_chars < 30:
        raise OCRError(
            "This PDF appears to be a scanned image without an embedded text layer. "
            "Please upload the pages as JPG/PNG photos or configure a Vision LLM API key / Tesseract OCR for scanned PDFs.",
            code="scanned_pdf_no_text",
            details={"page_count": len(reader.pages)},
        )

    combined = "\n\n".join(
        f"[Page {p['page_number']}]\n{p['text']}" for p in pages if p["text"].strip()
    )
    return {
        "text": combined,
        "pages": [p for p in pages if p["text"].strip()],
        "page_count": len(reader.pages),
        "ocr_engine": "pypdf (native PDF text layer)",
        "confidence": 0.98,
        "warnings": [],
    }


def _ocr_with_tesseract(image_path: Path, tesseract_path: str) -> Tuple[str, float]:
    """Run local Tesseract OCR if installed."""
    import pytesseract  # type: ignore[import-untyped]

    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    with Image.open(image_path) as raw:
        processed = _preprocess_image_for_ocr(raw)
        text = pytesseract.image_to_string(processed, config="--psm 6")
        try:
            data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
            confs = [float(c) for c in data.get("conf", []) if str(c) not in ("-1", "") and float(c) >= 0]
            avg_conf = round((sum(confs) / len(confs)) / 100.0, 2) if confs else 0.75
        except Exception:
            avg_conf = 0.75
    return text.strip(), avg_conf


def _ocr_with_windows_winrt(image_path: Path) -> Tuple[str, float]:
    """
    Use Windows 10/11 built-in Windows.Media.Ocr.OcrEngine via PowerShell (offline, zero install).
    """
    if os.name != "nt":
        raise OCRError("Windows OCR is only available on Windows.", code="winrt_unavailable")

    escaped_path = str(image_path.resolve()).replace("'", "''")
    ps_script = f"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.DataWriter, Windows.Storage.Streams, ContentType=WindowsRuntime]

function Await($WinRtTask, $ResultType) {{
    $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    }})[0]
    $netTask = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}}

$bytes = [System.IO.File]::ReadAllBytes('{escaped_path}')
$mem = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
$writer = New-Object Windows.Storage.Streams.DataWriter($mem.GetOutputStreamAt(0))
$writer.WriteBytes($bytes)
[void]$writer.StoreAsync()
$writer.FlushAsync() | Out-Null
$mem.Seek(0)
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($mem)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {{
    throw 'No Windows OCR language pack installed.'
}}
$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$lines = $result.Lines | ForEach-Object {{ $_.Text }}
$mem.Dispose()
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$lines -join "`n"
"""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "Windows OCR failed").strip()
        raise OCRError(f"Windows OCR failed: {err[:240]}", code="winrt_failed")
    text = (proc.stdout or "").strip()
    return text, 0.84


def _ocr_with_vision_llm(image_path: Path, mime_type: str) -> Tuple[str, str, float]:
    """Transcribe legal document image verbatim using configured Vision LLM API."""
    image_bytes = image_path.read_bytes()
    b64 = base64.b64encode(image_bytes).decode("ascii")
    prompt = (
        "You are a precise legal document OCR engine. Transcribe ALL visible text from this image verbatim. "
        "Preserve headings, clause numbers, paragraph breaks, dates, monetary values, and party names exactly as written. "
        "If any word or section is genuinely unreadable or cut off, write [ILLEGIBLE]. "
        "Do NOT summarize, interpret, or invent any text. Output only the extracted text."
    )

    if OPENAI_API_KEY or OPENROUTER_API_KEY:
        is_openrouter = not OPENAI_API_KEY and bool(OPENROUTER_API_KEY)
        url = (
            "https://openrouter.ai/api/v1/chat/completions"
            if is_openrouter
            else "https://api.openai.com/v1/chat/completions"
        )
        api_key = OPENROUTER_API_KEY if is_openrouter else OPENAI_API_KEY
        model = OPENROUTER_VISION_MODEL if is_openrouter else OPENAI_VISION_MODEL
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "temperature": 0.0,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                    ],
                }
            ],
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            provider_label = f"{'OpenRouter' if is_openrouter else 'OpenAI'} Vision ({model})"
            return text, provider_label, 0.94

    if GEMINI_API_KEY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": mime_type, "data": b64}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.0},
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return text, f"Gemini Vision ({GEMINI_MODEL})", 0.94

    raise OCRError("No Vision LLM API key configured.", code="no_vision_key")


def extract_document_text(file_path: Path, mime_type: str) -> Dict[str, Any]:
    """
    Main entry point: extract real text from a PDF or image file.
    Returns dict with keys: text, pages, page_count, ocr_engine, confidence, warnings.
    """
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf_text(file_path)

    # Validate image and assess quality
    try:
        with Image.open(file_path) as img:
            quality = _assess_image_quality(img)
    except OCRError:
        raise
    except Exception as exc:
        raise OCRError(
            f"The uploaded image file could not be opened or is corrupted. ({exc})",
            code="invalid_image",
        )

    warnings: List[str] = list(quality.get("warnings", []))
    errors: List[str] = []

    # Tier 1: Vision LLM OCR (highest accuracy for legal photos when configured)
    if OPENAI_API_KEY or OPENROUTER_API_KEY or GEMINI_API_KEY:
        try:
            text, engine_label, conf = _ocr_with_vision_llm(file_path, mime_type)
            if len(text) >= 15:
                return {
                    "text": f"[Page 1]\n{text}",
                    "pages": [{"page_number": 1, "text": text}],
                    "page_count": 1,
                    "ocr_engine": engine_label,
                    "confidence": conf,
                    "warnings": warnings,
                }
            errors.append("Vision OCR returned very little text.")
        except Exception as exc:
            errors.append(f"Vision OCR unavailable: {exc}")

    # Tier 2: Tesseract OCR (if installed)
    tesseract_path = _find_tesseract()
    if tesseract_path:
        try:
            text, conf = _ocr_with_tesseract(file_path, tesseract_path)
            if len(text) >= 15:
                return {
                    "text": f"[Page 1]\n{text}",
                    "pages": [{"page_number": 1, "text": text}],
                    "page_count": 1,
                    "ocr_engine": "Tesseract OCR",
                    "confidence": conf,
                    "warnings": warnings,
                }
            errors.append("Tesseract OCR could not detect sufficient readable text.")
        except Exception as exc:
            errors.append(f"Tesseract OCR failed: {exc}")

    # Tier 3: Windows native OCR (built-in offline WinRT)
    if os.name == "nt":
        try:
            text, conf = _ocr_with_windows_winrt(file_path)
            if len(text) >= 15:
                return {
                    "text": f"[Page 1]\n{text}",
                    "pages": [{"page_number": 1, "text": text}],
                    "page_count": 1,
                    "ocr_engine": "Windows Built-in OCR (Offline)",
                    "confidence": conf,
                    "warnings": warnings,
                }
            errors.append("Windows OCR did not detect enough readable text in the image.")
        except Exception as exc:
            errors.append(str(exc))

    # No OCR engine succeeded
    detail_msg = " ".join(errors[:2])
    raise OCRError(
        "Unable to extract text from this image automatically. "
        "Please upload a clearer, well-lit image or a text-based PDF, or configure Tesseract OCR / "
        "an LLM Vision API key (OPENAI_API_KEY, OPENROUTER_API_KEY, or GEMINI_API_KEY) in .env. "
        + (f"Details: {detail_msg}" if detail_msg else ""),
        code="unreadable_or_no_ocr",
        details={"errors": errors, "quality": quality},
    )
