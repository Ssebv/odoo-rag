"""Retrieval metrics. A hit is a chunk from the expected source that contains the expected phrase."""
import re
from statistics import median


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def rank_of_hit(hits, source: str, phrase: str) -> int | None:
    wanted = normalize(phrase)
    for rank, hit in enumerate(hits, start=1):
        if hit.source == source and wanted in normalize(f"{hit.heading} {hit.text}"):
            return rank
    return None


def recall_at(ranks: list[int | None], k: int) -> float:
    return sum(1 for r in ranks if r is not None and r <= k) / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    return sum(1 / r for r in ranks if r is not None) / len(ranks)


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(p * len(ordered)))]


def p50(values: list[float]) -> float:
    return median(values)
