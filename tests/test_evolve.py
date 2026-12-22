import json
import random

import pytest

from rsilab.evolve import Search, read, step
from rsilab.tasks.algo import tasks

GOOD = "```python\ndef pack(items, capacity):\n    return list(range(len(items)))\n```"


def row():
    return tasks.problem("bins_plain", 0)


def test_hidden_tests_never_reach_the_search(tmp_path):
    problem = row()
    path = tmp_path / "p.jsonl"
    path.write_text(problem.to_json() + "\n")
    (loaded,) = read(path, 0, None)
    assert loaded.tests == problem.public
    assert not any(t["args"] in json.dumps(vars(loaded)) for t in problem.tests)


def test_refuses_problems_without_public_cases(tmp_path):
    problem = row()
    problem.public = []
    path = tmp_path / "p.jsonl"
    path.write_text(problem.to_json() + "\n")
    with pytest.raises(SystemExit):
        read(path, 0, None)


def test_parent_appears_only_after_something_works():
    search, rng = Search(row()), random.Random(0)
    step([search], lambda messages: ["nonsense"] * len(messages), 2, rng)
    assert "earlier program" not in search.message(rng)
    step([search], lambda messages: [GOOD] * len(messages), 2, rng)
    assert "list(range(len(items)))" in search.message(rng)
    assert len(search.texts) == 4
