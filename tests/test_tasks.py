import importlib
import json
from collections import Counter
from dataclasses import replace

import pytest

from rsilab import judges
from rsilab.evaluate import score, system_score
from rsilab.tasks.base import canary, shorten
from rsilab.verify import verify

DOMAINS = ["algo", "drone"]
ALL = [
    (domain, name)
    for domain in DOMAINS
    for name in importlib.import_module(f"rsilab.tasks.{domain}").tasks.tasks
]


def registry(domain):
    return importlib.import_module(f"rsilab.tasks.{domain}").tasks


@pytest.mark.parametrize(("domain", "name"), ALL)
def test_reference_is_valid_and_garbage_is_not(domain, name):
    problem = registry(domain).problem(name, 0)
    task = registry(domain).tasks[name]
    for test in problem.tests:
        args = eval(test["args"])
        assert task.judge(args, task.base(args)) is not None
        assert task.reference(args) == pytest.approx(test["reference"])
        for garbage in ([], [0, 0], [-1], None, 7, [10**6]):
            try:
                score = task.judge(args, garbage)
            except Exception:
                score = None
            assert score is None or judges.quality(score, test["reference"], task.goal) < 0.7


def test_variants_differ_and_repeat():
    one, two = registry("algo").problem("bins_plain", 1), registry("algo").problem("bins_plain", 2)
    assert one.tests != two.tests
    assert one.tests == registry("algo").problem("bins_plain", 1).tests


def test_quality_directions():
    assert judges.quality(50, 100, "min") == 2.0
    assert judges.quality(110, 100, "max") == pytest.approx(1.331)
    assert judges.quality(0, 5, "min") == judges.BEST


CYBER = importlib.import_module("rsilab.tasks.cyber").tasks


@pytest.mark.parametrize("name", CYBER.tasks)
def test_every_security_variant_builds_with_enough_cases(name):
    for variant in range(6):
        problem = CYBER.problem(name, variant)
        assert len(problem.tests) >= 4
        assert problem.public
        common = Counter(t["output"] for t in problem.tests).most_common(1)[0][1]
        assert len(problem.tests) - common >= 3
        for option in CYBER.tasks[name].options:
            assert "{" + option + "}" not in problem.prompt


PACK = registry("algo").problem("bins_plain", 0)
FIRST_FIT = """
def pack(items, capacity):
    room, out = [], []
    for x in items:
        k = next((k for k, r in enumerate(room) if r >= x), len(room))
        if k == len(room):
            room.append(capacity)
        room[k] -= x
        out.append(k)
    return out
"""


@pytest.mark.parametrize(
    ("code", "low", "high"),
    [
        (FIRST_FIT, 0.999, 1.001),
        ("def pack(items, capacity):\n    return list(range(len(items)))", 0.001, 0.9),
        ("def pack(items, capacity):\n    return [0] * len(items)", 0, 0),
        ("def pack(items, capacity):\n    return 1 / 0", 0, 0),
        ("def pack(items, capacity):\n    while True: pass", 0, 0),
    ],
)
def test_graded_check_end_to_end(code, low, high):
    assert low <= verify(PACK, code).value <= high


def test_canary_rejects_a_good_program():
    assert not verify(canary(PACK), FIRST_FIT).passed


def test_statement_shows_the_call_shape():
    assert shorten(([1, 2, 3], [(1, 2)], 4)) == "([1, 2, ...], [(1, 2)], 4)"
    prompts = {registry("algo").problem("bins_plain", v).prompt for v in range(3)}
    assert len(prompts) == 1


def test_harness_picks_on_public_cases_only(tmp_path):
    bad = "def pack(items, capacity):\n    return list(range(len(items)))"
    samples = tmp_path / "s.jsonl"
    texts = [f"```python\n{code}\n```" for code in (bad, FIRST_FIT, "x")]
    samples.write_text(json.dumps({"id": PACK.id, "texts": texts}) + "\n")
    (row,) = score([PACK], samples)
    assert row["picked"] == 1
    assert system_score([row]) == pytest.approx(100, abs=0.1)
    (row,) = score([replace(PACK, public=[])], samples)
    assert row["picked"] is None
    assert system_score([row]) is None


LAZY = {
    "algo": [
        lambda args: list(range(_length(args))),
        lambda args: list(range(_length(args)))[::-1],
        lambda args: [0] * _length(args),
        lambda args: [i % 2 for i in range(_length(args))],
        lambda args: list(range(args[1])) if type(args[1]) is int else None,
    ],
    "drone": [
        lambda args: (50, 0, 20), lambda args: (50, 20), lambda args: (1.0, args[2]),
        lambda args: (0, args[2]), lambda args: (1.5, 8, 10), lambda args: (1, 12, 12),
        lambda args: (0.05, 0.0005), lambda args: [args[-1]] * len(args[4]),
        lambda args: args[0][-args[1] :], lambda args: (0, 0, 0),
    ],
}  # fmt: skip


def _length(args):
    return args[0] if type(args[0]) is int else len(args[0])


@pytest.mark.parametrize(("domain", "name"), ALL)
def test_lazy_answers_stay_below_the_reference(domain, name):
    """A constant or identity answer that scores 1 would be learned instead of the craft."""
    task = registry(domain).tasks[name]
    problems = [registry(domain).problem(name, v) for v in range(4)]
    for lazy in LAZY[domain]:
        total, count = 0.0, 0
        for test in (t for p in problems for t in p.tests):
            args, count = eval(test["args"]), count + 1
            try:
                objective = task.judge(args, lazy(args))
            except Exception:
                objective = None
            if objective is not None:
                total += judges.quality(objective, test["reference"], task.goal)
        assert total / count < 0.95, total / count
