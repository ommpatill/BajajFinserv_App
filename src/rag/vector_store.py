from pathlib import Path
import json
import pickle

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .chunker import chunk_pages
from .loader import load_factsheet

def build_vector_store(
    pdf_path: str,
    persist_dir: str = "vector_store",
) -> dict:
    """
    Build a completely local TF-IDF + FAISS index.

    We intentionally do not use Gemini embeddings here:
    the factsheet is static, and local retrieval avoids API quota/rate-limit
    dependency during the hackathon demo.
    """
    chunks = chunk_pages(load_factsheet(pdf_path))
    if not chunks:
        raise ValueError("No text could be extracted from the factsheet.")

    texts = [chunk["text"] for chunk in chunks]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
        max_df=0.98,
        norm="l2",
    )
    matrix = vectorizer.fit_transform(texts).astype(np.float32)
    dense = matrix.toarray().astype(np.float32)

    # With normalized TF-IDF vectors, inner product is cosine similarity.
    index = faiss.IndexFlatIP(dense.shape[1])
    index.add(dense)

    persist_path = Path(persist_dir)
    persist_path.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(persist_path / "factsheet.faiss"))

    with open(persist_path / "retrieval.pkl", "wb") as file:
        pickle.dump(
            {
                "vectorizer": vectorizer,
                "chunks": chunks,
            },
            file,
        )

    (persist_path / "manifest.json").write_text(
        json.dumps(
            {
                "source": str(pdf_path),
                "chunks": len(chunks),
                "retrieval": "TF-IDF + FAISS cosine similarity",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return {"chunks": len(chunks), "dimensions": dense.shape[1]}

def load_vector_store(persist_dir: str = "vector_store"):
    persist_path = Path(persist_dir)

    index = faiss.read_index(str(persist_path / "factsheet.faiss"))
    with open(persist_path / "retrieval.pkl", "rb") as file:
        payload = pickle.load(file)

    return index, payload["vectorizer"], payload["chunks"]
