import pytest

from ragbench.data import load_corpus, load_questions

SAMPLE = """# Title

## Alpha

The first sentence is here. The second sentence follows it. A third one ends the paragraph.

## Beta

Beta has its own paragraph about something else entirely. It is short.
"""


@pytest.fixture(scope="session")
def corpus():
    return load_corpus()


@pytest.fixture(scope="session")
def questions():
    return load_questions()


@pytest.fixture
def sample():
    return SAMPLE
