"""BM25 keyword retriever.

BM25 is the classic ranking function behind Elasticsearch and OpenSearch. It
scores a chunk higher when it contains rare query words, with diminishing
returns for repeated words and a penalty for very long chunks. Using it here
keeps the benchmark offline and deterministic; the comparison between
chunking strategies carries over to embedding search because both suffer
when the answer is cut in half or buried in a huge chunk.
"""
from __future__ import annotations

import math
from collections import Counter

from .chunkers import Chunk
from .text import terms


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self._tfs = [Counter(terms(c.searchable)) for c in chunks]
        self._lens = [sum(tf.values()) for tf in self._tfs]
        self.avgdl = (sum(self._lens) / len(self._lens)) if chunks else 0.0
        df: Counter = Counter()
        for tf in self._tfs:
            df.update(tf.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def score(self, query_terms: list[str], i: int) -> float:
        tf, dl = self._tfs[i], self._lens[i]
        s = 0.0
        for t in query_terms:
            f = tf.get(t)
            if not f:
                continue
            denom = f + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1.0))
            s += self.idf[t] * f * (self.k1 + 1) / denom
        return s

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        """Return the top ``k`` chunks with their scores, best first.

        Ties are broken by document order so results are deterministic.
        """
        q = terms(query)
        scored = [(self.score(q, i), i) for i in range(len(self.chunks))]
        scored = [(s, i) for s, i in scored if s > 0]
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [(self.chunks[i], s) for s, i in scored[:k]]
