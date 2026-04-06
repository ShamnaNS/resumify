from pathlib import Path

import pdfplumber
from docx import Document

from app.utils.text_cleaning import clean_text


def parse(file_path: Path) -> str:
    """Extract text from a PDF or DOCX file."""
    ext = file_path.suffix.lower()

    if ext == ".pdf":
        return _parse_pdf(file_path)
    elif ext == ".docx":
        return _parse_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _parse_pdf(file_path: Path) -> str:
    pages_text = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
    raw = "\n".join(pages_text)
    return clean_text(raw)


def _parse_docx(file_path: Path) -> str:
    doc = Document(str(file_path))

    parts = []
    # Extract paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text)

    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    raw = "\n".join(parts)
    return clean_text(raw)
