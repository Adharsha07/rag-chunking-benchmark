import pytest

from ragbench.data import Question, load_corpus, load_questions
from ragbench.text import normalize


def test_corpus_has_eight_docs(corpus):
    assert len(corpus) == 8


def test_question_ids_unique(questions):
    ids = [q.id for q in questions]
    assert len(ids) == len(set(ids))


def test_every_question_points_to_a_real_doc(questions, corpus):
    for q in questions:
        assert q.doc in corpus, q.id


def test_every_evidence_fragment_appears_exactly_once(questions, corpus):
    for q in questions:
        text = normalize(corpus[q.doc])
        for frag in q.fragments:
            assert text.count(normalize(frag)) == 1, (q.id, frag)


def test_some_questions_are_multi_part(questions):
    multi = [q for q in questions if q.multi_part]
    assert 5 <= len(multi) < len(questions)


def test_list_evidence_becomes_tuple():
    q = Question("x", "d", "q?", ["a", "b"])
    assert q.fragments == ("a", "b")
    assert hash(q)


def test_missing_corpus_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_corpus(tmp_path)


def test_custom_corpus_and_questions(tmp_path):
    (tmp_path / "a.md").write_text("# A\n\nHello world.")
    qfile = tmp_path / "q.jsonl"
    qfile.write_text('{"id": "1", "doc": "a", "question": "hi?", "evidence": "Hello world"}\n\n')
    assert load_corpus(tmp_path) == {"a": "# A\n\nHello world."}
    assert load_questions(qfile)[0].evidence == "Hello world"
