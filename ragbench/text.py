"""Small text helpers: tokenizing, sentence splitting and normalizing.

Everything here is deterministic and dependency-free so the benchmark runs
offline. "Tokens" are word pieces and punctuation marks from a simple regex.
Real LLM tokenizers (BPE) give somewhat different counts, but the *relative*
sizes of chunks are what matter for comparing strategies.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

TOKEN_RE = re.compile(r"\w+|[^\w\s]")
# A sentence ends at . ! or ? followed by whitespace, or at a line break.
SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+|\n+")
WORD_RE = re.compile(r"[a-z0-9_]+")

STOPWORDS = frozenset(
    """a an and are as at be by can do does for from has have how if in is it
    its of on or that the their them then there these this to was what when
    where which who why will with within after before each every much many
    long often""".split()
)


@dataclass(frozen=True)
class Span:
    """A piece of a document identified by character offsets."""

    start: int
    end: int


def token_spans(text: str) -> list[Span]:
    """Return the character span of every token in ``text``."""
    return [Span(m.start(), m.end()) for m in TOKEN_RE.finditer(text)]


def count_tokens(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def sentence_spans(text: str) -> list[Span]:
    """Split ``text`` into sentence spans (headings count as sentences).

    Spans are trimmed of surrounding whitespace and never empty.
    """
    spans: list[Span] = []
    pos = 0
    for m in SENTENCE_END_RE.finditer(text):
        _add_trimmed(text, pos, m.start(), spans)
        pos = m.end()
    _add_trimmed(text, pos, len(text), spans)
    return spans


def _add_trimmed(text: str, start: int, end: int, out: list[Span]) -> None:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if end > start:
        out.append(Span(start, end))


def normalize(text: str) -> str:
    """Collapse all whitespace runs to single spaces."""
    return " ".join(text.split())


def _stem(word: str) -> str:
    """A tiny suffix stripper so 'invitations' matches 'invitation'."""
    for suffix in ("ations", "ation", "ings", "ing", "ies", "es", "ed", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            if suffix == "ies":
                return word[: -len(suffix)] + "y"
            return word[: -len(suffix)]
    return word


def terms(text: str) -> list[str]:
    """Lowercased, stemmed content words used for retrieval and similarity."""
    return [_stem(w) for w in WORD_RE.findall(text.lower()) if w not in STOPWORDS]
