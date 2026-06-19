"""
pdf_processor.py
Extracts clean text from an uploaded PDF using PyMuPDF (fitz).
Designed to take an in-memory uploaded file (Streamlit's UploadedFile)
so nothing ever needs to be written to disk.
"""

import re
from dataclasses import dataclass

import fitz  # PyMuPDF


@dataclass
class PDFExtractionResult:
    raw_text: str
    total_pages: int
    char_count: int
    per_page_text: list[str]


def _clean_text(text: str) -> str:
    """Normalize whitespace/hyphenation artifacts without destroying numbers,
    dates, or currency symbols - those are exactly what we need to verify."""
    # Re-join words split across a line break by a hyphen, e.g. "grow-\nth" -> "growth"
    text = re.sub(r"-\n(?=[a-z])", "", text)
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse runs of spaces/tabs (but keep newlines for structure)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def extract_text_from_pdf(uploaded_file) -> PDFExtractionResult:
    """
    Accepts a Streamlit UploadedFile (or any file-like object with .read()).
    Returns raw text, total page count, and character count.
    """
    file_bytes = uploaded_file.read()
    if not file_bytes:
        raise ValueError("The uploaded PDF appears to be empty.")

    doc = fitz.open(stream=file_bytes, filetype="pdf")

    if doc.is_encrypted:
        # Try an empty-password unlock (common for "owner password only" PDFs);
        # if that fails, surface a clear error instead of silently returning nothing.
        if not doc.authenticate(""):
            raise ValueError(
                "This PDF is password-protected. Please upload an unlocked PDF."
            )

    per_page_text = []
    for page in doc:
        page_text = page.get_text("text")
        per_page_text.append(_clean_text(page_text))

    doc.close()

    raw_text = "\n\n".join(per_page_text).strip()

    if not raw_text:
        raise ValueError(
            "No extractable text was found in this PDF. "
            "It may be a scanned/image-only document - try a text-based PDF."
        )

    return PDFExtractionResult(
        raw_text=raw_text,
        total_pages=len(per_page_text),
        char_count=len(raw_text),
        per_page_text=per_page_text,
    )


def truncate_for_llm(text: str, max_chars: int = 18000) -> str:
    """Gemini 2.5 Flash has a huge context window, but we still cap input to
    keep latency/cost predictable for very large documents (product thinking:
    a 200-page PDF shouldn't silently take 5 minutes and blow the budget)."""
    if len(text) <= max_chars:
        return text
    head = text[: int(max_chars * 0.7)]
    tail = text[-int(max_chars * 0.3):]
    return f"{head}\n\n[... document truncated for length ...]\n\n{tail}"
