import importlib

import pytest

from rsilab import judges
from rsilab.tasks.base import canary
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
        assert task.judge(args, task.base(args)) == pytest.approx(test["reference"])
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
    assert judges.quality(110, 100, "max") == pytest.approx(1.1)
    assert judges.quality(0, 5, "min") == judges.BEST


CYBER = importlib.import_module("rsilab.tasks.cyber").tasks


@pytest.mark.parametrize("name", CYBER.tasks)
def test_every_security_variant_builds_with_enough_cases(name):
    for variant in range(6):
        problem = CYBER.problem(name, variant)
        assert len(problem.tests) >= 6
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
        ("def pack(items, capacity):\n    return list(range(len(items)))", 0.05, 0.9),
        ("def pack(items, capacity):\n    return [0] * len(items)", 0, 0),
        ("def pack(items, capacity):\n    return 1 / 0", 0, 0),
        ("def pack(items, capacity):\n    while True: pass", 0, 0),
    ],
)
def test_graded_check_end_to_end(code, low, high):
    assert low <= verify(PACK, code).value <= high


def test_canary_rejects_a_good_program():
    assert not verify(canary(PACK), FIRST_FIT).passed
