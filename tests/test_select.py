import json
import random

import pytest

from rsilab import select
from rsilab.select import choose, leaked, parses


def fenced(code):
    return f"```python\n{code}\n```"


TEXTS = [fenced("a=1"), fenced("a = 1"), fenced("b=2"), fenced("c=("), "no code"]


def test_tests_arm_keeps_only_accepted_and_drops_copies():
    assert choose(TEXTS, [1, 1, 0, 0, 0], "tests", 4, random.Random(0)) == ["a=1"]


@pytest.mark.parametrize("arm", ["random", "compiles"])
def test_controls_match_the_count_of_the_tests_arm(arm):
    for seed in range(20):
        assert len(choose(TEXTS, [1, 0, 1, 0, 0], arm, 4, random.Random(seed))) == 2


def test_random_arm_ignores_the_verdict():
    seen = {choose(TEXTS, [1, 0, 0, 0, 0], "random", 4, random.Random(s))[0] for s in range(50)}
    assert seen == {"a=1", "b=2", "c=("}


def test_compiles_arm_never_takes_broken_code():
    for seed in range(50):
        assert "c=(" not in choose(TEXTS, [1, 0, 1, 0, 0], "compiles", 4, random.Random(seed))


def test_parses():
    assert parses("x=1")
    assert not parses("x=(")
    assert not parses("")


def test_leak_detection_survives_small_edits():
    words = [f"w{i}" for i in range(100)]
    original, edited = " ".join(words), " ".join(["intro", *words[:60], "changed", *words[61:]])
    other = " ".join(f"z{i}" for i in range(100))
    assert leaked({"copy": edited, "clean": other}, [original]) == {"copy"}
    assert leaked({"copy": edited}, []) == set()


def test_same_statement_forms_one_pool(tmp_path, monkeypatch):
    ids = ["a/1", "a/2"]
    base = {"kind": "score", "prompt": "same task", "starter": ""}
    texts = {"a/1": [fenced("x=1"), fenced("x=2")], "a/2": [fenced("x=3"), fenced("x=4")]}
    values = {"a/1": [0.1, 0.2], "a/2": [0.9, 1.1]}
    files = {
        "p.jsonl": [{"id": i, **base} for i in ids],
        "s.jsonl": [{"id": i, "texts": texts[i]} for i in ids],
        "s.scores.jsonl": [{"id": i, "value": values[i], "passed": [0, 0]} for i in ids],
    }
    for name, rows in files.items():
        (tmp_path / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    options = ["--problems", "p.jsonl", "--samples", "s.jsonl", "--out", "o.jsonl"]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["select", *options])
    select.main()
    kept = [json.loads(line)["completion"] for line in (tmp_path / "o.jsonl").open()]
    assert sorted(kept) == [fenced("x=3"), fenced("x=4")]
