"""Trusted judges for graded tasks. They run outside the sandbox, on parsed answers only.

A judge gets the call arguments and the candidate's answer, and returns the objective, or None when
the answer breaks a rule. Domain modules register theirs with `@judge`.
"""

from collections.abc import Callable
from importlib import import_module

Judge = Callable[[tuple, object], float | None]
_JUDGES: dict[str, Judge] = {}
SHARPNESS = 3
"""Exponent on the ratio: a valid but lazy answer is often within 10% of a sensible one."""
BEST = 2.0
"""Cap on quality, so one lucky case cannot dominate a mean."""


def judge(name: str) -> Callable[[Judge], Judge]:
    def register(function: Judge) -> Judge:
        if name in _JUDGES:
            raise ValueError(f"judge {name} already exists")
        _JUDGES[name] = function
        return function

    return register


def get(name: str) -> Judge:
    """`algo.tsp` lives in rsilab.tasks.algo."""
    if name not in _JUDGES:
        import_module(f"rsilab.tasks.{name.split('.')[0]}")
    return _JUDGES[name]


def quality(objective: float, reference: float, goal: str) -> float:
    """1 matches the reference method; above 1 beats it. `goal` is min or max."""
    if goal == "max":
        ratio = objective / reference if reference > 0 else 0.0
    elif objective <= 0:
        ratio = BEST
    else:
        ratio = reference / objective
    return min(BEST, max(0.0, ratio) ** SHARPNESS)
