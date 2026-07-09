"""
document_processor.py
Handles secure validation and text extraction from PDF, DOCX, and TXT files.
"""

import os
import io
import fitz  # PyMuPDF
import docx
import pytesseract
from PIL import Image
from config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB


def validate_file(uploaded_file) -> tuple[bool, str]:
    """Validates extension and size of a Streamlit UploadedFile. Returns (is_valid, message)."""
    if uploaded_file is None:
        return False, "No file provided."

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"

    size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return False, f"File too large ({size_mb:.1f} MB). Max allowed is {MAX_FILE_SIZE_MB} MB."

    return True, "Valid file."


def extract_text(uploaded_file) -> str:
    """Dispatches to the correct extractor based on file extension."""
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    file_bytes = uploaded_file.getvalue()

    if ext == ".pdf":
        return _extract_from_pdf(file_bytes)
    elif ext == ".docx":
        return _extract_from_docx(file_bytes)
    elif ext == ".txt":
        return _extract_from_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")


def _extract_from_pdf(file_bytes: bytes) -> str:
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            text_parts = [page.get_text() for page in pdf]
    except Exception:
        # Covers fitz.FileDataError and any other low-level parser failure -
        # surface ONE friendly message instead of a raw library traceback.
        raise ValueError(
            "This file could not be read as a PDF. It may be corrupted, "
            "password-protected, or not a valid PDF at all."
        )

    text = "\n".join(text_parts).strip()

    if text:
        return text

    # No text layer found -> likely a scanned/image-only PDF. Fall back to OCR
    # instead of failing outright (this covers the "OCR for Scanned Documents"
    # bonus feature from the task brief).
    ocr_text = _extract_via_ocr(file_bytes)
    if not ocr_text:
        raise ValueError(
            "No extractable text found, even after OCR. The file may be corrupted "
            "or contain only images with no legible text."
        )
    return ocr_text


def _extract_via_ocr(file_bytes: bytes) -> str:
    """Renders each PDF page to an image and runs Tesseract OCR on it."""
    ocr_parts = []
    with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
        for page in pdf:
            # Higher DPI = sharper image = better OCR accuracy, at the cost of speed.
            pix = page.get_pixmap(dpi=300)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            page_text = pytesseract.image_to_string(img)
            ocr_parts.append(page_text)
    return "\n".join(ocr_parts).strip()


def _extract_from_docx(file_bytes: bytes) -> str:
    import io
    document = docx.Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]

    # Also pull text from tables, since contracts often put payment terms in tables.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)

    text = "\n".join(paragraphs).strip()
    if not text:
        raise ValueError("No extractable text found in this DOCX file.")
    return text


def _extract_from_txt(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            text = file_bytes.decode(encoding).strip()
            if text:
                return text
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode this TXT file.")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """
    Splits text into overlapping chunks for embedding/semantic search.
    Overlap preserves context across chunk boundaries (important for clauses
    that span sentence breaks).
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks
