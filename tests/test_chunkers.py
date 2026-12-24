import pytest

from ragbench.chunkers import (
    Chunk,
    FixedSizeChunker,
    HeaderEnriched,
    RecursiveChunker,
    SemanticChunker,
    SentenceChunker,
    default_strategies,
)
from ragbench.text import TOKEN_RE, count_tokens, sentence_spans


def all_tokens(text):
    return TOKEN_RE.findall(text)


def test_chunk_text_is_exact_slice(sample):
    for name, chunker in default_strategies().items():
        for c in chunker.chunk("d", sample):
            assert c.text == sample[c.start : c.end], name


def test_every_strategy_produces_chunks_for_every_doc(corpus):
    for name, chunker in default_strategies().items():
        for doc_id, text in corpus.items():
            chunks = chunker.chunk(doc_id, text)
            assert chunks, (name, doc_id)
            assert [c.index for c in chunks] == list(range(len(chunks)))
            assert all(c.doc_id == doc_id for c in chunks)


def test_non_overlapping_strategies_cover_all_text(corpus):
    """Without overlap, the chunks together hold every word exactly once."""
    for name, chunker in default_strategies().items():
        if "overlap" in name:
            continue
        for text in corpus.values():
            joined = " ".join(c.text for c in chunker.chunk("d", text))
            assert all_tokens(joined) == all_tokens(text), name


def test_chunks_are_in_document_order(corpus):
    for name, chunker in default_strategies().items():
        chunks = chunker.chunk("d", corpus["billing"])
        starts = [c.start for c in chunks]
        assert starts == sorted(starts), name


# Fixed size ---------------------------------------------------------------

def test_fixed_size_respects_size():
    text = " ".join(f"w{i}" for i in range(100))
    chunks = FixedSizeChunker(10).chunk("d", text)
    assert len(chunks) == 10
    assert all(c.tokens == 10 for c in chunks)


def test_fixed_size_last_chunk_can_be_short():
    text = " ".join(f"w{i}" for i in range(25))
    chunks = FixedSizeChunker(10).chunk("d", text)
    assert [c.tokens for c in chunks] == [10, 10, 5]


def test_fixed_size_overlap_repeats_tokens():
    text = " ".join(f"w{i}" for i in range(20))
    chunks = FixedSizeChunker(10, overlap=5).chunk("d", text)
    assert chunks[0].text.split()[-5:] == chunks[1].text.split()[:5]
    assert chunks[-1].text.endswith("w19")


def test_fixed_size_overlap_does_not_emit_redundant_tail():
    text = " ".join(f"w{i}" for i in range(10))
    assert len(FixedSizeChunker(10, overlap=3).chunk("d", text)) == 1


def test_fixed_size_can_cut_mid_sentence():
    text = "alpha beta gamma delta. epsilon zeta."
    chunks = FixedSizeChunker(3).chunk("d", text)
    assert chunks[0].text == "alpha beta gamma"


@pytest.mark.parametrize("size,overlap", [(0, 0), (-1, 0), (5, 5), (5, -1)])
def test_fixed_size_rejects_bad_settings(size, overlap):
    with pytest.raises(ValueError):
        FixedSizeChunker(size, overlap)


def test_empty_text_gives_no_chunks():
    for chunker in default_strategies().values():
        assert chunker.chunk("d", "") == []


# Sentence ------------------------------------------------------------------

def test_sentence_chunker_never_splits_a_sentence(corpus):
    chunker = SentenceChunker(40)
    for text in corpus.values():
        bounds = {(c.start, c.end) for c in chunker.chunk("d", text)}
        starts = {b[0] for b in bounds}
        ends = {b[1] for b in bounds}
        sents = sentence_spans(text)
        sent_starts = {s.start for s in sents}
        sent_ends = {s.end for s in sents}
        assert starts <= sent_starts
        assert ends <= sent_ends


def test_sentence_chunker_respects_budget_unless_one_sentence_is_too_long():
    text = "Short one. " * 20
    for c in SentenceChunker(12).chunk("d", text):
        assert c.tokens <= 12


def test_sentence_chunker_keeps_long_sentence_whole():
    long = " ".join(["word"] * 30) + "."
    chunks = SentenceChunker(10).chunk("d", long + " Tail.")
    assert chunks[0].text == long
    assert chunks[1].text == "Tail."


def test_sentence_overlap_repeats_last_sentence():
    text = "A one two. B one two. C one two. D one two."
    chunks = SentenceChunker(8, overlap=1).chunk("d", text)
    assert chunks[0].text == "A one two. B one two."
    assert chunks[1].text.startswith("B one two.")


def test_sentence_overlap_always_progresses():
    long = " ".join(["x"] * 20) + "."
    text = f"{long} {long} {long}"
    chunks = SentenceChunker(5, overlap=3).chunk("d", text)
    assert len(chunks) == 3


@pytest.mark.parametrize("kwargs", [{"max_tokens": 0}, {"max_tokens": 10, "overlap": -1}])
def test_sentence_chunker_rejects_bad_settings(kwargs):
    with pytest.raises(ValueError):
        SentenceChunker(**kwargs)


# Recursive -----------------------------------------------------------------

def test_recursive_keeps_small_doc_whole():
    text = "## Head\nShort body."
    chunks = RecursiveChunker(100).chunk("d", text)
    assert len(chunks) == 1


def test_recursive_starts_sections_with_heading(sample):
    chunks = RecursiveChunker(30).chunk("d", sample)
    beta = [c for c in chunks if "Beta has" in c.text][0]
    assert beta.text.startswith("## Beta")


def test_recursive_does_not_merge_across_sections(corpus):
    for c in RecursiveChunker(96).chunk("d", corpus["billing"]):
        assert c.text.count("## ") <= 1


def test_recursive_respects_budget_when_possible(corpus):
    for text in corpus.values():
        for c in RecursiveChunker(60).chunk("d", text):
            assert c.tokens <= 60


def test_recursive_falls_back_to_words_for_long_runs():
    text = " ".join(["word"] * 50)
    chunks = RecursiveChunker(10).chunk("d", text)
    assert all(c.tokens <= 10 for c in chunks)
    assert len(chunks) == 5


def test_recursive_rejects_bad_size():
    with pytest.raises(ValueError):
        RecursiveChunker(0)


# Semantic ------------------------------------------------------------------

def test_semantic_breaks_at_topic_shift():
    text = (
        "Cats purr when cats are happy. Cats sleep a lot. "
        "Rockets need fuel to launch rockets. Rockets reach orbit."
    )
    chunks = SemanticChunker(100, break_percentile=0).chunk("d", text)
    assert [c.text for c in chunks] == [
        "Cats purr when cats are happy. Cats sleep a lot.",
        "Rockets need fuel to launch rockets. Rockets reach orbit.",
    ]


def test_semantic_headings_start_new_chunk(sample):
    chunks = SemanticChunker(200, break_percentile=0).chunk("d", sample)
    assert any(c.text.startswith("## Beta") for c in chunks)


def test_semantic_respects_max_tokens(corpus):
    for text in corpus.values():
        for c in SemanticChunker(40).chunk("d", text):
            # Only a single long sentence may exceed the ceiling.
            assert c.tokens <= 40 or len(sentence_spans(c.text)) == 1


def test_semantic_min_tokens_makes_bigger_chunks(corpus):
    small = SemanticChunker(96).chunk("d", corpus["billing"])
    bigger = SemanticChunker(96, min_tokens=32).chunk("d", corpus["billing"])
    assert len(bigger) < len(small)


def test_semantic_gap_similarity_count(sample):
    chunker = SemanticChunker(50)
    sents = sentence_spans(sample)
    sims = chunker.gap_similarities(sample, sents)
    assert len(sims) == len(sents) - 1
    assert all(0.0 <= s <= 1.0 + 1e-9 for s in sims)


@pytest.mark.parametrize(
    "kwargs",
    [{"max_tokens": 0}, {"max_tokens": 10, "break_percentile": 101}, {"max_tokens": 10, "min_tokens": 11}],
)
def test_semantic_rejects_bad_settings(kwargs):
    with pytest.raises(ValueError):
        SemanticChunker(**kwargs)


# Header enrichment ---------------------------------------------------------

def test_header_enriched_adds_title_and_section(sample):
    chunks = HeaderEnriched(RecursiveChunker(30)).chunk("d", sample)
    beta = [c for c in chunks if "Beta has" in c.text][0]
    assert beta.searchable.startswith("Title > Beta\n")
    assert beta.text.startswith("## Beta")  # what the model sees is unchanged


def test_header_enriched_keeps_same_boundaries(corpus):
    plain = RecursiveChunker(96).chunk("d", corpus["api_limits"])
    rich = HeaderEnriched(RecursiveChunker(96)).chunk("d", corpus["api_limits"])
    assert [(c.start, c.end) for c in plain] == [(c.start, c.end) for c in rich]


def test_plain_chunk_searchable_is_text():
    c = Chunk("d", 0, 0, 5, "hello")
    assert c.searchable == "hello"
    assert c.tokens == count_tokens("hello")
