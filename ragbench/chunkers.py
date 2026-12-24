"""Chunking strategies.

Every chunker turns one document into a list of :class:`Chunk` objects whose
``text`` is an exact slice of the document (``doc[start:end]``). Keeping the
offsets makes it easy to test coverage and to see where boundaries fall.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from .text import Span, count_tokens, sentence_spans, terms, token_spans


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    index: int
    start: int
    end: int
    text: str
    # Text that is indexed for retrieval. Usually the same as ``text``, but
    # header enrichment prepends the document title and section heading.
    index_text: str = field(default="", compare=False)

    @property
    def tokens(self) -> int:
        return count_tokens(self.text)

    @property
    def searchable(self) -> str:
        return self.index_text or self.text


def _make_chunks(doc_id: str, text: str, spans: list[Span]) -> list[Chunk]:
    return [
        Chunk(doc_id, i, s.start, s.end, text[s.start : s.end])
        for i, s in enumerate(spans)
    ]


class Chunker:
    """Base class. Subclasses implement :meth:`spans`."""

    name = "base"

    def spans(self, text: str) -> list[Span]:  # pragma: no cover - abstract
        raise NotImplementedError

    def chunk(self, doc_id: str, text: str) -> list[Chunk]:
        return _make_chunks(doc_id, text, self.spans(text))


class FixedSizeChunker(Chunker):
    """Cut every ``size`` tokens, optionally repeating ``overlap`` tokens.

    This ignores the meaning of the text entirely, so a boundary can land in
    the middle of a sentence. Overlap reduces that risk at the price of
    storing and retrieving some text twice.
    """

    def __init__(self, size: int, overlap: int = 0):
        if size <= 0:
            raise ValueError("size must be positive")
        if not 0 <= overlap < size:
            raise ValueError("overlap must be >= 0 and smaller than size")
        self.size = size
        self.overlap = overlap

    def spans(self, text: str) -> list[Span]:
        toks = token_spans(text)
        if not toks:
            return []
        step = self.size - self.overlap
        out = []
        for i in range(0, len(toks), step):
            window = toks[i : i + self.size]
            out.append(Span(window[0].start, window[-1].end))
            if i + self.size >= len(toks):
                break
        return out


class SentenceChunker(Chunker):
    """Pack whole sentences into chunks of at most ``max_tokens``.

    A sentence is never split, so a fact stated in one sentence always lands
    in one chunk. ``overlap`` repeats the last N sentences of a chunk at the
    start of the next one. A single sentence longer than ``max_tokens``
    becomes its own (oversized) chunk.
    """

    def __init__(self, max_tokens: int, overlap: int = 0):
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        if overlap < 0:
            raise ValueError("overlap must be >= 0")
        self.max_tokens = max_tokens
        self.overlap = overlap

    def spans(self, text: str) -> list[Span]:
        sents = sentence_spans(text)
        sizes = [count_tokens(text[s.start : s.end]) for s in sents]
        return _pack(sents, sizes, self.max_tokens, self.overlap)


def _pack(units: list[Span], sizes: list[int], max_tokens: int, overlap: int = 0) -> list[Span]:
    """Greedily group consecutive units while the token total fits."""
    out: list[Span] = []
    i = 0
    n = len(units)
    while i < n:
        j = i
        total = 0
        while j < n and (j == i or total + sizes[j] <= max_tokens):
            total += sizes[j]
            j += 1
        out.append(Span(units[i].start, units[j - 1].end))
        if j >= n:
            break
        # Step back by ``overlap`` units but always make progress.
        i = max(j - overlap, i + 1)
    return out


class RecursiveChunker(Chunker):
    """Split on the biggest natural boundary first, then smaller ones.

    Mirrors LangChain's ``RecursiveCharacterTextSplitter``: try section
    headings, then paragraphs, then lines, then sentences, then words. Any
    piece still bigger than ``max_tokens`` is split again with the next
    separator. Small neighbouring pieces are merged back together up to the
    size limit, so chunks follow the document's own structure.
    """

    # (separator, offset of the cut inside the separator)
    SEPARATORS: tuple[tuple[str, int], ...] = (
        ("\n## ", 1),  # cut before the heading so it starts the next piece
        ("\n\n", 2),
        ("\n", 1),
        (". ", 2),
        (" ", 1),
    )

    def __init__(self, max_tokens: int):
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        self.max_tokens = max_tokens

    def spans(self, text: str) -> list[Span]:
        pieces = self._split(text, Span(0, len(text)), 0)
        pieces = [p for p in (_trim(text, p) for p in pieces) if p is not None]
        if not pieces:
            return []
        sizes = [count_tokens(text[p.start : p.end]) for p in pieces]
        merged: list[Span] = []
        cur, cur_size = pieces[0], sizes[0]
        for p, size in zip(pieces[1:], sizes[1:]):
            # Never merge across a section heading: keep sections separate.
            starts_section = text.startswith("#", p.start)
            if cur_size + size <= self.max_tokens and not starts_section:
                cur, cur_size = Span(cur.start, p.end), cur_size + size
            else:
                merged.append(cur)
                cur, cur_size = p, size
        merged.append(cur)
        return merged

    def _split(self, text: str, span: Span, level: int) -> list[Span]:
        if count_tokens(text[span.start : span.end]) <= self.max_tokens:
            return [span]
        if level >= len(self.SEPARATORS):
            return [span]
        sep, cut = self.SEPARATORS[level]
        cuts = []
        pos = text.find(sep, span.start, span.end)
        while pos != -1:
            cuts.append(pos + cut)
            pos = text.find(sep, pos + len(sep), span.end)
        if not cuts:
            return self._split(text, span, level + 1)
        bounds = [span.start, *cuts, span.end]
        out: list[Span] = []
        for a, b in zip(bounds, bounds[1:]):
            if b > a:
                out.extend(self._split(text, Span(a, b), level + 1))
        return out


def _trim(text: str, span: Span) -> Span | None:
    start, end = span.start, span.end
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return Span(start, end) if end > start else None


def _cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b[k] for k, v in a.items() if k in b)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb)


class SemanticChunker(Chunker):
    """Start a new chunk where the topic shifts between sentences.

    Real semantic chunkers compare sentence *embeddings*. To stay offline we
    compare bag-of-words vectors of a small window of sentences on each side
    of a gap. Gaps whose similarity is in the lowest ``break_percentile`` of
    the document become boundaries. Headings always start a new chunk,
    ``max_tokens`` is a hard ceiling, and a topic break is ignored until the
    chunk has at least ``min_tokens`` (otherwise most chunks would be one
    sentence long).
    """

    def __init__(
        self,
        max_tokens: int,
        break_percentile: float = 30.0,
        window: int = 1,
        min_tokens: int = 0,
    ):
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        if not 0 <= min_tokens <= max_tokens:
            raise ValueError("min_tokens must be between 0 and max_tokens")
        if not 0 <= break_percentile <= 100:
            raise ValueError("break_percentile must be between 0 and 100")
        self.max_tokens = max_tokens
        self.break_percentile = break_percentile
        self.window = window
        self.min_tokens = min_tokens

    def gap_similarities(self, text: str, sents: list[Span]) -> list[float]:
        bags = [Counter(terms(text[s.start : s.end])) for s in sents]
        sims = []
        for gap in range(1, len(sents)):
            left = sum((bags[k] for k in range(max(0, gap - self.window), gap)), Counter())
            right = sum((bags[k] for k in range(gap, min(len(sents), gap + self.window))), Counter())
            sims.append(_cosine(left, right))
        return sims

    def spans(self, text: str) -> list[Span]:
        sents = sentence_spans(text)
        if not sents:
            return []
        sims = self.gap_similarities(text, sents)
        threshold = _percentile(sims, self.break_percentile) if sims else 0.0
        sizes = [count_tokens(text[s.start : s.end]) for s in sents]
        out: list[Span] = []
        start_idx, total = 0, sizes[0]
        for i in range(1, len(sents)):
            heading = text.startswith("#", sents[i].start)
            topic_shift = sims[i - 1] <= threshold and total >= self.min_tokens
            too_big = total + sizes[i] > self.max_tokens
            if heading or topic_shift or too_big:
                out.append(Span(sents[start_idx].start, sents[i - 1].end))
                start_idx, total = i, sizes[i]
            else:
                total += sizes[i]
        out.append(Span(sents[start_idx].start, sents[-1].end))
        return out


def _percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    rank = (len(ordered) - 1) * pct / 100.0
    lo, hi = math.floor(rank), math.ceil(rank)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


class HeaderEnriched(Chunker):
    """Wrap another chunker and prepend title + section heading to the indexed text.

    The chunk the model sees is unchanged; only the text used for *search*
    gets the extra context. This helps short chunks that never mention the
    topic word (for example a sentence about "the header" inside an API page).
    """

    def __init__(self, inner: Chunker):
        self.inner = inner

    def spans(self, text: str) -> list[Span]:
        return self.inner.spans(text)

    def chunk(self, doc_id: str, text: str) -> list[Chunk]:
        title = ""
        headings: list[tuple[int, str]] = []
        offset = 0
        for line in text.splitlines(keepends=True):
            stripped = line.strip()
            if stripped.startswith("# ") and not title:
                title = stripped[2:]
            elif stripped.startswith("## "):
                headings.append((offset, stripped[3:]))
            offset += len(line)
        out = []
        for c in self.inner.chunk(doc_id, text):
            section = ""
            for pos, name in headings:
                if pos <= c.start:
                    section = name
            prefix = " > ".join(p for p in (title, section) if p)
            out.append(Chunk(c.doc_id, c.index, c.start, c.end, c.text, f"{prefix}\n{c.text}"))
        return out


def default_strategies() -> dict[str, Chunker]:
    """The strategies compared by ``python -m ragbench run``."""
    return {
        "fixed-48": FixedSizeChunker(48),
        "fixed-96": FixedSizeChunker(96),
        "fixed-192": FixedSizeChunker(192),
        "fixed-96-overlap-24": FixedSizeChunker(96, overlap=24),
        "sentence-96": SentenceChunker(96),
        "sentence-96-overlap-1": SentenceChunker(96, overlap=1),
        "recursive-96": RecursiveChunker(96),
        "semantic-96": SemanticChunker(96, min_tokens=32),
        "recursive-96+headers": HeaderEnriched(RecursiveChunker(96)),
    }
