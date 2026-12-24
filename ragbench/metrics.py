"""Retrieval metrics.

A question counts as answered at rank r when the top r chunks, taken
together, contain every labelled evidence fragment in full. A fragment cut
across two chunks is never "contained", which is exactly the failure bad
chunking causes. Multi-part questions need several fragments, so chunks
that are too small push the second fact out of the top k.
"""
from __future__ import annotations

from .chunkers import Chunk
from .text import normalize


def contains_evidence(chunk: Chunk, evidence: str) -> bool:
    return normalize(evidence) in normalize(chunk.text)


def first_hit_rank(ranked: list[Chunk], evidence: str | tuple[str, ...]) -> int | None:
    """Smallest 1-based rank r where the top r chunks hold every fragment, or None."""
    fragments = (evidence,) if isinstance(evidence, str) else tuple(evidence)
    missing = set(fragments)
    for rank, chunk in enumerate(ranked, start=1):
        missing = {f for f in missing if not contains_evidence(chunk, f)}
        if not missing:
            return rank
    return None


def recall_at_k(ranks: list[int | None], k: int) -> float:
    """Share of questions whose evidence appears in the top ``k`` chunks."""
    if not ranks:
        return 0.0
    return sum(1 for r in ranks if r is not None and r <= k) / len(ranks)


def mrr(ranks: list[int | None], cutoff: int = 10) -> float:
    """Mean reciprocal rank: 1 for a hit at rank 1, 1/2 at rank 2, 0 if missed."""
    if not ranks:
        return 0.0
    return sum(1.0 / r for r in ranks if r is not None and r <= cutoff) / len(ranks)
