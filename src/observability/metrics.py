from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Optional


@dataclass
class RequestMetrics:
    latency_ms: float = 0.0
    model: str = "N/A"
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    estimated_tokens: bool = False
    retrieved_chunks: list[dict[str, Any]] = field(default_factory=list)


class LatencyTimer:
    def __enter__(self) -> "LatencyTimer":
        self.started_at = perf_counter()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.elapsed_ms = (perf_counter() - self.started_at) * 1000
