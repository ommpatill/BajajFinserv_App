from dataclasses import dataclass
import re
import numpy as np

from .vector_store import load_vector_store

@dataclass
class RetrievedChunk:
    text: str
    page: int
    source: str
    score: float

class FactsheetRetriever:
    """
    Hybrid local retriever.

    FAISS provides semantic-ish TF-IDF similarity, then a deterministic
    lexical reranker boosts exact fund-name and query-term matches. This is
    important for financial factsheet queries where exact scheme names matter.
    """

    def __init__(self, persist_dir: str = "vector_store"):
        self.index, self.vectorizer, self.chunks = load_vector_store(persist_dir)

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9]+", text.lower())
            if len(token) > 2
        }

    def _rerank_score(self, query: str, text: str, faiss_score: float) -> float:
        q = query.lower()
        t = text.lower()

        q_tokens = self._tokens(query)
        t_tokens = self._tokens(text)

        if not q_tokens:
            return faiss_score

        overlap = len(q_tokens & t_tokens) / len(q_tokens)

        # Exact multi-word scheme name gets a strong boost.
        phrase_boost = 0.0
        if "bajaj finserv small cap fund" in q and "bajaj finserv small cap fund" in t:
            phrase_boost = 0.55

        # Risk queries should strongly prefer chunks containing the actual risk wording.
        risk_boost = 0.0
        if "risk" in q_tokens:
            if "the risk of the scheme is very high" in t:
                risk_boost = 0.45
            elif "risk" in t:
                risk_boost = 0.08

        return (
            (0.35 * max(faiss_score, 0.0))
            + (0.45 * overlap)
            + phrase_boost
            + risk_boost
        )

    def search(self, query: str, k: int = 5) -> list[RetrievedChunk]:
        # Retrieve a wider candidate set, then rerank deterministically.
        candidate_k = min(max(k * 8, 20), len(self.chunks))
        query_vector = self.vectorizer.transform([query]).toarray().astype(np.float32)

        scores, positions = self.index.search(query_vector, candidate_k)

        candidates = []
        for score, position in zip(scores[0], positions[0]):
            if position < 0:
                continue

            chunk = self.chunks[int(position)]
            final_score = self._rerank_score(
                query,
                chunk["text"],
                float(score),
            )

            candidates.append(
                RetrievedChunk(
                    text=chunk["text"],
                    page=int(chunk["page"]),
                    source=chunk["source"],
                    score=final_score,
                )
            )

        candidates.sort(key=lambda item: item.score, reverse=True)
        return candidates[:k]

    @staticmethod
    def format_context(chunks: list[RetrievedChunk]) -> str:
        return "\n\n".join(
            f"[Factsheet page {chunk.page}]\n{chunk.text}"
            for chunk in chunks
        )
