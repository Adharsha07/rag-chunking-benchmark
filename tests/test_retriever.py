from ragbench.chunkers import Chunk
from ragbench.retriever import BM25


def make(texts):
    return [Chunk("d", i, 0, len(t), t) for i, t in enumerate(texts)]


def test_bm25_ranks_matching_chunk_first():
    chunks = make(["cats purr softly", "rockets reach orbit", "dogs bark loudly"])
    top = BM25(chunks).search("when do rockets reach orbit", k=1)
    assert top[0][0].text == "rockets reach orbit"


def test_bm25_rare_terms_weigh_more():
    chunks = make(["the plan plan plan", "the plan costs forty", "nothing here", "plan again"])
    top = BM25(chunks).search("plan costs", k=1)
    assert top[0][0].text == "the plan costs forty"


def test_bm25_returns_at_most_k():
    chunks = make([f"word{i} common" for i in range(10)])
    assert len(BM25(chunks).search("common", k=3)) == 3


def test_bm25_drops_zero_scores():
    chunks = make(["alpha", "beta"])
    assert BM25(chunks).search("gamma") == []


def test_bm25_ties_break_by_order():
    chunks = make(["same text", "same text"])
    hits = BM25(chunks).search("same", k=2)
    assert [c.index for c, _ in hits] == [0, 1]


def test_bm25_uses_index_text_when_present():
    chunks = [Chunk("d", 0, 0, 3, "abc", "Webhooks\nabc"), Chunk("d", 1, 0, 3, "xyz")]
    hits = BM25(chunks).search("webhooks", k=1)
    assert hits[0][0].index == 0


def test_bm25_empty_index():
    assert BM25([]).search("anything") == []


def test_bm25_scores_descend():
    chunks = make(["fee fee fee", "fee", "fee charge", "other"])
    scores = [s for _, s in BM25(chunks).search("fee charge", k=4)]
    assert scores == sorted(scores, reverse=True)
