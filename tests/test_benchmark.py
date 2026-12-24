import pytest

from ragbench.benchmark import (
    Pricing,
    StrategyResult,
    analyze,
    evaluate,
    pareto_front,
    rank_results,
    run_benchmark,
)
from ragbench.chunkers import FixedSizeChunker, SentenceChunker, default_strategies
from ragbench.data import Question


@pytest.fixture(scope="module")
def results():
    return run_benchmark()


def fake(name, recall, ctx, mrr=0.5):
    return StrategyResult(name, 3, 10, 50.0, 500, recall, recall, recall, mrr, ctx, 0.0, 0.0, 0, 0)


def test_one_result_per_strategy(results):
    assert {r.name for r in results} == set(default_strategies())


def test_metrics_are_in_range(results):
    for r in results:
        assert 0 <= r.recall_at_1 <= r.recall_at_k <= 1
        assert 0 <= r.mrr <= 1
        assert 0 <= r.recall_multi_part <= 1
        assert r.split_evidence + r.ranked_out == len(r.misses)


def test_benchmark_is_deterministic(results):
    again = run_benchmark()
    assert [r.to_dict() for r in again] == [r.to_dict() for r in results]


def test_overlap_reduces_split_answers(results):
    by = {r.name: r for r in results}
    assert by["fixed-96-overlap-24"].split_evidence < by["fixed-96"].split_evidence


def test_sentence_aware_strategies_never_split_evidence(results):
    by = {r.name: r for r in results}
    for name in ("sentence-96", "sentence-96-overlap-1", "recursive-96", "semantic-96"):
        assert by[name].split_evidence == 0, name


def test_tiny_fixed_chunks_split_the_most(results):
    worst = max(results, key=lambda r: r.split_evidence)
    assert worst.name == "fixed-48"


def test_bigger_chunks_cost_more(results):
    by = {r.name: r for r in results}
    assert by["fixed-192"].avg_context_tokens > by["fixed-96"].avg_context_tokens > by["fixed-48"].avg_context_tokens
    assert by["fixed-192"].llm_cost_per_1k_queries > by["fixed-48"].llm_cost_per_1k_queries


def test_overlap_inflates_index(results):
    by = {r.name: r for r in results}
    assert by["fixed-96-overlap-24"].index_tokens > by["fixed-96"].index_tokens


def test_pricing_scales_cost(corpus, questions):
    cheap = evaluate("s", SentenceChunker(96), corpus, questions, pricing=Pricing(1.0))
    dear = evaluate("s", SentenceChunker(96), corpus, questions, pricing=Pricing(10.0))
    assert dear.llm_cost_per_1k_queries == pytest.approx(cheap.llm_cost_per_1k_queries * 10, rel=1e-3)


def test_higher_k_never_lowers_recall(corpus, questions):
    r1 = evaluate("s", SentenceChunker(96), corpus, questions, k=1)
    r5 = evaluate("s", SentenceChunker(96), corpus, questions, k=5)
    assert r5.recall_at_k >= r1.recall_at_k
    assert r5.avg_context_tokens > r1.avg_context_tokens


def test_split_versus_ranked_out_classification():
    corpus = {"d": "alpha beta gamma delta epsilon. zeta eta theta iota kappa."}
    q = [Question("1", "d", "gamma delta?", "gamma delta epsilon")]
    split = evaluate("f", FixedSizeChunker(3), corpus, q)
    assert split.split_evidence == 1 and split.ranked_out == 0
    whole = evaluate("s", SentenceChunker(50), corpus, q)
    assert whole.recall_at_k == 1.0 and not whole.misses


def test_rank_results_orders_by_recall_then_context():
    a, b, c = fake("a", 0.9, 300), fake("b", 0.9, 200), fake("c", 0.95, 900)
    assert [r.name for r in rank_results([a, b, c])] == ["c", "b", "a"]


def test_pareto_front_drops_dominated():
    a, b, c = fake("a", 0.9, 300), fake("b", 0.95, 200), fake("c", 0.8, 100)
    assert [r.name for r in pareto_front([a, b, c])] == ["c", "b"]


def test_analyze_picks_best_value_within_tolerance():
    a, b = fake("big", 1.0, 1000), fake("small", 0.97, 200)
    result = analyze([a, b])
    assert result.winner.name == "big"
    assert result.best_value.name == "small"
    assert any("fewer tokens" in f for f in result.findings)


def test_analyze_best_value_is_winner_when_nothing_close():
    a, b = fake("big", 1.0, 1000), fake("small", 0.5, 200)
    assert analyze([a, b]).best_value.name == "big"


def test_analyze_requires_results():
    with pytest.raises(ValueError):
        analyze([])


def test_analyze_real_results(results):
    analysis = analyze(results)
    assert analysis.winner.recall_at_k == max(r.recall_at_k for r in results)
    assert analysis.best_value in analysis.front or analysis.best_value is analysis.winner
    assert len(analysis.findings) >= 4


def test_recall_per_1k_tokens():
    assert fake("a", 0.5, 250).recall_per_1k_tokens == pytest.approx(2.0)
    assert fake("a", 0.5, 0).recall_per_1k_tokens == 0.0
    assert "recall_per_1k_tokens" in fake("a", 0.5, 250).to_dict()
