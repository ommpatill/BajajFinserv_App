import time
import ollama

from src.rag.retriever import FactsheetRetriever


class FundService:
    """Factsheet-grounded mutual-fund Q&A using local Ollama."""

    MODEL = "qwen2.5:0.5b-instruct"

    def __init__(self):
        self.retriever = FactsheetRetriever()

    def answer(self, question: str, top_k: int = 5) -> dict:
        start = time.perf_counter()

        chunks = self.retriever.search(question, k=top_k)

        if not chunks:
            return {
                "answer": "This information is unavailable in the provided factsheet.",
                "sources": [],
                "model": self.MODEL,
                "latency_ms": 0,
                "input_tokens": 0,
                "output_tokens": 0,
            }

        context = self.retriever.format_context(chunks)

        prompt = f"""
You are a Bajaj Finserv Mutual Fund Assistant.

STRICT RULES:
- Answer ONLY from the FACTSHEET CONTEXT.
- Never use outside knowledge.
- Never invent numbers, returns, risk levels, dates, or fund details.
- Do not give personalized financial advice.
- If the answer is not supported by the context, say:
  "This information is unavailable in the provided factsheet."
- Keep the answer concise.
- Mention the factsheet page when relevant.

FACTSHEET CONTEXT:
{context}

QUESTION:
{question}
"""

        response = ollama.chat(
            model=self.MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a strict retrieval-grounded financial "
                        "information assistant."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        answer = response["message"]["content"].strip()

        usage = response.get("prompt_eval_count", 0)
        output_tokens = response.get("eval_count", 0)

        return {
            "answer": answer,
            "sources": [
                {
                    "page": chunk.page,
                    "score": round(chunk.score, 3),
                    "source": chunk.source,
                }
                for chunk in chunks
            ],
            "model": self.MODEL,
            "latency_ms": round(
                (time.perf_counter() - start) * 1000,
                2,
            ),
            "input_tokens": usage,
            "output_tokens": output_tokens,
        }