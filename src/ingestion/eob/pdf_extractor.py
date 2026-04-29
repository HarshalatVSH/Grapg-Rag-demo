"""PDF EOB text extraction using pdfplumber."""

from pathlib import Path


def extract_text(path: Path) -> str:
    """Extract plain text from an EOB PDF file."""
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
