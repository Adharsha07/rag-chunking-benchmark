import json

from ragbench.cli import main


def test_run_prints_table_and_winner(capsys):
    assert main(["run"]) == 0
    out = capsys.readouterr().out
    assert "| strategy |" in out
    assert "Winner:" in out
    assert "Best value:" in out


def test_run_json(capsys):
    assert main(["run", "--json", "--k", "2"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["winner"]
    assert payload["results"][0]["k"] == 2
    assert payload["findings"]


def test_chunks_command(capsys):
    assert main(["chunks", "recursive-96", "billing"]) == 0
    assert "--- chunk 0" in capsys.readouterr().out


def test_chunks_unknown_strategy(capsys):
    assert main(["chunks", "nope", "billing"]) == 2
    assert "unknown strategy" in capsys.readouterr().err


def test_chunks_unknown_doc(capsys):
    assert main(["chunks", "fixed-48", "nope"]) == 2


def test_bad_k_rejected(capsys):
    import pytest

    with pytest.raises(SystemExit):
        main(["run", "--k", "0"])
