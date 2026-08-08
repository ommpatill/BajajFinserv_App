import re

def chunk_pages(pages: list[dict], chunk_size: int = 1400, overlap: int = 220) -> list[dict]:
    """Create page-aware chunks and retain source/page metadata."""
    chunks = []

    for page in pages:
        text = re.sub(r"\s+", " ", page["text"]).strip()
        if not text:
            continue

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))

            if end < len(text):
                boundary = max(
                    text.rfind(". ", start, end),
                    text.rfind(": ", start, end),
                    text.rfind("; ", start, end),
                )
                if boundary > start + chunk_size // 2:
                    end = boundary + 1

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "page": page["page"],
                    "source": page["source"],
                })

            if end >= len(text):
                break
            start = max(end - overlap, start + 1)

    return chunks
