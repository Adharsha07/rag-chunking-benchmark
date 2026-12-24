from ragbench.text import count_tokens, normalize, sentence_spans, terms, token_spans


def test_count_tokens_counts_words_and_punctuation():
    assert count_tokens("Hello, world!") == 4


def test_token_spans_match_text():
    text = "Costs $40 per seat."
    spans = token_spans(text)
    assert [text[s.start : s.end] for s in spans] == ["Costs", "$", "40", "per", "seat", "."]


def test_empty_text_has_no_tokens():
    assert count_tokens("") == 0
    assert token_spans("   ") == []


def test_sentence_spans_split_on_terminal_punctuation():
    text = "One. Two! Three? Four"
    assert [text[s.start : s.end] for s in sentence_spans(text)] == ["One.", "Two!", "Three?", "Four"]


def test_sentence_spans_keep_decimals_together():
    text = "Storage is $0.023 per GB. Next sentence."
    parts = [text[s.start : s.end] for s in sentence_spans(text)]
    assert parts == ["Storage is $0.023 per GB.", "Next sentence."]


def test_headings_are_their_own_sentence():
    text = "## Plans\nThere are three plans."
    parts = [text[s.start : s.end] for s in sentence_spans(text)]
    assert parts == ["## Plans", "There are three plans."]


def test_sentence_spans_are_trimmed_and_non_empty():
    text = "  First.   \n\n  Second.  "
    for s in sentence_spans(text):
        piece = text[s.start : s.end]
        assert piece and piece == piece.strip()


def test_normalize_collapses_whitespace():
    assert normalize("a \n\n b\tc") == "a b c"


def test_terms_drop_stopwords_and_stem():
    assert terms("The invitations expire") == ["invit", "expire"]
    assert terms("How long are queries kept") == ["query", "kept"]


def test_terms_lowercase():
    assert terms("SEV1 Incidents") == ["sev1", "incident"]
