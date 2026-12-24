from ragbench.chunkers import Chunk
from ragbench.metrics import contains_evidence, first_hit_rank, mrr, recall_at_k


def c(text, i=0):
    return Chunk("d", i, 0, len(text), text)


def test_contains_evidence_ignores_whitespace_differences():
    assert contains_evidence(c("costs $40\nper seat"), "costs $40 per seat")


def test_contains_evidence_needs_whole_fragment():
    assert not contains_evidence(c("costs $40"), "costs $40 per seat")


def test_first_hit_rank_single():
    ranked = [c("nope"), c("the answer is 42"), c("answer is 42 too")]
    assert first_hit_rank(ranked, "answer is 42") == 2


def test_first_hit_rank_none_when_missing():
    assert first_hit_rank([c("a"), c("b")], "zzz") is None


def test_first_hit_rank_multi_part_needs_all_fragments():
    ranked = [c("fact one here"), c("noise"), c("fact two here")]
    assert first_hit_rank(ranked, ("fact one", "fact two")) == 3
    assert first_hit_rank(ranked[:2], ("fact one", "fact two")) is None


def test_first_hit_rank_multi_part_in_one_chunk():
    assert first_hit_rank([c("fact one and fact two")], ("fact one", "fact two")) == 1


def test_recall_at_k():
    ranks = [1, 2, None, 5]
    assert recall_at_k(ranks, 1) == 0.25
    assert recall_at_k(ranks, 3) == 0.5
    assert recall_at_k(ranks, 5) == 0.75


def test_mrr():
    assert mrr([1, 2, None, 4]) == (1 + 0.5 + 0 + 0.25) / 4


def test_mrr_cutoff():
    assert mrr([20], cutoff=10) == 0.0


def test_empty_metrics_are_zero():
    assert recall_at_k([], 3) == 0.0
    assert mrr([]) == 0.0
