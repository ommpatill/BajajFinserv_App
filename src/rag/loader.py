from pathlib import Path
import pymupdf

def load_factsheet(pdf_path: str | Path) -> list[dict]:
    """Extract page-aware text from the supplied factsheet."""
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"Factsheet not found: {pdf_path}")

    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append({
                    "page": page_no,
                    "text": text,
                    "source": pdf_path.name,
                })
    return pages
