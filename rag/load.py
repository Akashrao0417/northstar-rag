"""Step 2 — Load: read every PDF in a folder into plain text.

We keep one record per PDF page so every answer can say exactly where it came from
(file name + page number).
"""
from pathlib import Path

from pypdf import PdfReader


def load_pdfs(folder):
    """Return a list like [{"source": "SOP-RF_refund.pdf", "page": 1, "text": "..."}, ...]."""
    pages = []
    for pdf_path in sorted(Path(folder).glob("*.pdf")):
        reader = PdfReader(pdf_path)
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():  # skip blank pages (e.g. scanned images with no text layer)
                pages.append({"source": pdf_path.name, "page": page_number, "text": text})
    if not pages:
        raise FileNotFoundError(f"No readable PDFs found in {folder}")
    return pages
