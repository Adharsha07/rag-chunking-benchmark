"""Load the bundled corpus and labelled questions."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Question:
    id: str
    doc: str
    question: str
    # Exact fragment(s) of the document that answer the question. A list means
    # the answer needs several facts, and all must reach the model.
    evidence: str | tuple[str, ...]

    def __post_init__(self):
        if isinstance(self.evidence, list):
            object.__setattr__(self, "evidence", tuple(self.evidence))

    @property
    def fragments(self) -> tuple[str, ...]:
        return (self.evidence,) if isinstance(self.evidence, str) else self.evidence

    @property
    def multi_part(self) -> bool:
        return len(self.fragments) > 1


def load_corpus(path: Path | None = None) -> dict[str, str]:
    """Return ``{doc_id: text}`` for every ``*.md`` file, sorted by name."""
    folder = Path(path) if path else DATA_DIR / "corpus"
    docs = {p.stem: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md"))}
    if not docs:
        raise FileNotFoundError(f"no .md documents in {folder}")
    return docs


def load_questions(path: Path | None = None) -> list[Question]:
    file = Path(path) if path else DATA_DIR / "questions.jsonl"
    out = []
    with open(file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(Question(**json.loads(line)))
    return out
