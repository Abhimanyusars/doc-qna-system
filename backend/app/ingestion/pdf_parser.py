from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber


def extract_text_pymupdf(file_path: Path) -> str:
    """Fast PDF text extraction using PyMuPDF."""
    doc = fitz.open(file_path)
    pages: list[str] = []
    for page in doc:
        text = page.get_text("text").strip()
        if text:
            pages.append(text)
    doc.close()
    return "\n\n".join(pages)


def extract_text_pdfplumber(file_path: Path) -> str:
    """Fallback parser for table-heavy PDFs."""
    pages: list[str] = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = (page.extract_text() or "").strip()
            if text:
                pages.append(text)
    return "\n\n".join(pages)


def parse_pdf(file_path: Path) -> str:
    """Parse PDF with PyMuPDF, falling back to pdfplumber for sparse results."""
    text = extract_text_pymupdf(file_path)
    if len(text.strip()) < 100:
        text = extract_text_pdfplumber(file_path)
    if not text.strip():
        raise ValueError(f"No extractable text found in {file_path.name}")
    return text
