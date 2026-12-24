"""Run every chunking strategy over the corpus and compare the results."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .chunkers import Chunk, Chunker, default_strategies
from .data import Question, load_corpus, load_questions
from .metrics import contains_evidence, first_hit_rank, mrr, recall_at_k
from .retriever import BM25


@dataclass(frozen=True)
class Pricing:
    """Assumed prices in US dollars per million tokens. Change to your model's."""

    llm_input_per_million: float = 3.00
    embedding_per_million: float = 0.02


@dataclass
class StrategyResult:
    name: str
    k: int
    n_chunks: int
    avg_chunk_tokens: float
    index_tokens: int
    recall_at_1: float
    recall_at_k: float
    recall_multi_part: float  # recall@k on questions that need several facts
    mrr: float
    avg_context_tokens: float
    llm_cost_per_1k_queries: float
    embedding_cost: float
    split_evidence: int  # a needed fragment was cut across a chunk boundary
    ranked_out: int  # answerable, but the right chunk was not in the top k
    misses: list[str] = field(default_factory=list)

    @property
    def recall_per_1k_tokens(self) -> float:
        """Recall@k earned per 1,000 context tokens: a value-for-money score."""
        if not self.avg_context_tokens:
            return 0.0
        return self.recall_at_k / (self.avg_context_tokens / 1000)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["recall_per_1k_tokens"] = round(self.recall_per_1k_tokens, 3)
        return d


def chunk_corpus(chunker: Chunker, corpus: dict[str, str]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc_id, text in corpus.items():
        chunks.extend(chunker.chunk(doc_id, text))
    return chunks


def evaluate(
    name: str,
    chunker: Chunker,
    corpus: dict[str, str],
    questions: list[Question],
    k: int = 3,
    pricing: Pricing = Pricing(),
) -> StrategyResult:
    chunks = chunk_corpus(chunker, corpus)
    retriever = BM25(chunks)
    ranks: list[int | None] = []
    context_tokens: list[int] = []
    split = ranked_out = 0
    multi_ranks: list[int | None] = []
    misses: list[str] = []
    for q in questions:
        hits = [c for c, _ in retriever.search(q.question, k=10)]
        rank = first_hit_rank(hits, q.evidence)
        ranks.append(rank)
        if q.multi_part:
            multi_ranks.append(rank)
        context_tokens.append(sum(c.tokens for c in hits[:k]))
        if rank is None or rank > k:
            doc_chunks = [c for c in chunks if c.doc_id == q.doc]
            answerable = all(
                any(contains_evidence(c, f) for c in doc_chunks) for f in q.fragments
            )
            if answerable:
                ranked_out += 1
            else:
                split += 1
            misses.append(q.id)
    index_tokens = sum(c.tokens for c in chunks)
    avg_ctx = sum(context_tokens) / len(context_tokens) if context_tokens else 0.0
    return StrategyResult(
        name=name,
        k=k,
        n_chunks=len(chunks),
        avg_chunk_tokens=round(index_tokens / len(chunks), 1) if chunks else 0.0,
        index_tokens=index_tokens,
        recall_at_1=round(recall_at_k(ranks, 1), 3),
        recall_at_k=round(recall_at_k(ranks, k), 3),
        recall_multi_part=round(recall_at_k(multi_ranks, k), 3),
        mrr=round(mrr(ranks), 3),
        avg_context_tokens=round(avg_ctx, 1),
        llm_cost_per_1k_queries=round(avg_ctx * 1000 * pricing.llm_input_per_million / 1e6, 4),
        embedding_cost=round(index_tokens * pricing.embedding_per_million / 1e6, 6),
        split_evidence=split,
        ranked_out=ranked_out,
        misses=misses,
    )


def run_benchmark(
    strategies: dict[str, Chunker] | None = None,
    corpus: dict[str, str] | None = None,
    questions: list[Question] | None = None,
    k: int = 3,
    pricing: Pricing = Pricing(),
) -> list[StrategyResult]:
    strategies = strategies if strategies is not None else default_strategies()
    corpus = corpus if corpus is not None else load_corpus()
    questions = questions if questions is not None else load_questions()
    return [evaluate(n, c, corpus, questions, k, pricing) for n, c in strategies.items()]


def rank_results(results: list[StrategyResult]) -> list[StrategyResult]:
    """Best first: highest recall@k, then MRR, then the smallest context."""
    return sorted(results, key=lambda r: (-r.recall_at_k, -r.mrr, r.avg_context_tokens, r.name))


def pareto_front(results: list[StrategyResult]) -> list[StrategyResult]:
    """Strategies that no other strategy beats on both recall and context size."""
    front = []
    for r in results:
        dominated = any(
            o is not r
            and o.recall_at_k >= r.recall_at_k
            and o.avg_context_tokens <= r.avg_context_tokens
            and (o.recall_at_k > r.recall_at_k or o.avg_context_tokens < r.avg_context_tokens)
            for o in results
        )
        if not dominated:
            front.append(r)
    return sorted(front, key=lambda r: r.avg_context_tokens)


@dataclass
class Analysis:
    winner: StrategyResult
    best_value: StrategyResult
    front: list[StrategyResult]
    findings: list[str]


def analyze(results: list[StrategyResult], tolerance: float = 0.05) -> Analysis:
    """Pick a winner and explain the result in plain sentences.

    ``best_value`` is the strategy with the smallest context among those
    within ``tolerance`` of the winner's recall: often the one you would
    actually ship, because every context token is paid for on every query.
    """
    if not results:
        raise ValueError("no results to analyze")
    ranked = rank_results(results)
    winner = ranked[0]
    close = [r for r in results if r.recall_at_k >= winner.recall_at_k - tolerance]
    best_value = min(close, key=lambda r: (r.avg_context_tokens, -r.recall_at_k, r.name))
    front = pareto_front(results)
    findings = [
        f"{winner.name} has the best recall@{winner.k} ({winner.recall_at_k:.0%}) "
        f"with {winner.avg_context_tokens:.0f} context tokens per query.",
    ]
    if best_value is not winner:
        saved = 1 - best_value.avg_context_tokens / winner.avg_context_tokens
        findings.append(
            f"{best_value.name} is within {tolerance:.0%} of that recall "
            f"({best_value.recall_at_k:.0%}) and sends {saved:.0%} fewer tokens, "
            f"so it is the best value."
        )
    worst_split = max(results, key=lambda r: r.split_evidence)
    if worst_split.split_evidence:
        findings.append(
            f"{worst_split.name} cut a needed fact in half for {worst_split.split_evidence} "
            f"questions, so no retrieval could answer them."
        )
    by_name = {r.name: r for r in results}
    for base, variant, label in (
        ("fixed-96", "fixed-96-overlap-24", "Overlap"),
        ("recursive-96", "recursive-96+headers", "Adding the title and heading to the index"),
    ):
        if base in by_name and variant in by_name:
            b, v = by_name[base], by_name[variant]
            delta = v.recall_at_k - b.recall_at_k
            findings.append(
                f"{label} changed recall@{b.k} by {delta:+.0%} "
                f"({b.name} {b.recall_at_k:.0%} -> {v.name} {v.recall_at_k:.0%})."
            )
    smallest = min(results, key=lambda r: r.avg_chunk_tokens)
    findings.append(
        f"{smallest.name} has the smallest chunks ({smallest.avg_chunk_tokens:.0f} tokens) and "
        f"answers {smallest.recall_multi_part:.0%} of multi-part questions, versus "
        f"{winner.recall_multi_part:.0%} for the winner."
    )
    biggest = max(results, key=lambda r: r.avg_chunk_tokens)
    if biggest.ranked_out:
        findings.append(
            f"{biggest.name} has the largest chunks; {biggest.ranked_out} answerable "
            f"questions still ranked outside the top {biggest.k}."
        )
    return Analysis(winner, best_value, front, findings)
