import json
from argparse import Namespace

import pytest

from rsilab import loop, meta


@pytest.fixture
def lab(tmp_path, monkeypatch):
    """A fake trial whose score depends on the recipe only."""
    monkeypatch.setattr(loop, "RUNS", tmp_path)
    monkeypatch.setattr(loop, "LEDGER", tmp_path / "ledger.jsonl")
    dev = tmp_path / "dev.jsonl"
    dev.write_text("".join(json.dumps({"id": str(i), "family": ""}) + "\n" for i in range(50)))
    monkeypatch.setattr(meta.domain, "load", lambda name: Namespace(dev=dev))
    (tmp_path / "m").mkdir()

    def with_score(score):
        def trial(recipe, seed, args, run):
            path = tmp_path / f"{meta.label(recipe)}_{seed}.scores.jsonl"
            rows = [{"id": str(i), "value": [score(recipe)], "passed": [0]} for i in range(50)]
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))
            return path

        monkeypatch.setattr(meta, "trial", trial)

    return with_score


ARGS = Namespace(name="m", domain="x", steps=40, seed=0)


def test_adopts_the_helpful_edit_only(lab):
    lab(lambda r: 0.5 if r["epochs"] == 4.0 else 0.2)
    champion = meta.run_meta(ARGS)
    assert champion["epochs"] == 4.0
    assert {**champion, "epochs": 2.0} == meta.START


def test_no_effect_keeps_the_start(lab):
    lab(lambda r: 0.3)
    assert meta.run_meta(ARGS) == meta.START


def test_every_edit_changes_one_field():
    for recipe in meta.neighbours(meta.START):
        assert sum(recipe[k] != meta.START[k] for k in meta.MENU) == 1
