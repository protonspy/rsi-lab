"""What a generated task is, and how a domain module registers its tasks."""

import random
from collections.abc import Callable
from dataclasses import dataclass, replace

from rsilab import judges
from rsilab.verify import Problem


@dataclass(frozen=True)
class Task:
    name: str
    signature: str
    text: str
    make: Callable[[random.Random], tuple]
    judge: judges.Judge
    base: Callable[[tuple], object]
    goal: str


class Registry:
    """The graded tasks of one domain. Each task's name is also its judge's name."""

    def __init__(self, domain: str):
        self.domain = domain
        self.tasks: dict[str, Task] = {}

    def add(self, name, signature, text, make, judge, base, goal="min") -> None:
        full = f"{self.domain}.{name}"
        judges.judge(full)(judge)
        self.tasks[name] = Task(full, signature, text, make, judge, base, goal)

    def problem(self, name: str, variant: int, cases: int = 3) -> Problem:
        """Variant k draws its own cases; the statement shows one tiny part of what to expect."""
        task = self.tasks[name]
        rng = random.Random(f"{task.name}/{variant}")
        tests = []
        while len(tests) < cases:
            args = task.make(rng)
            reference = task.judge(args, task.base(args))
            if reference is None or reference <= 0:
                raise ValueError(f"{task.name}: the reference method failed")
            tests.append({"args": repr(args), "reference": reference})
        prompt = f"{task.text}\n\nWrite `def {task.signature}:`."
        return Problem(
            f"{task.name}/{variant}", task.name, "score", prompt, tests, cpu_seconds=3,
            fn=task.signature.split("(")[0], checker=task.name, family=name,
            meta={"goal": task.goal},
        )  # fmt: skip


def canary(problem: Problem) -> Problem:
    """The same call must return two different answers, so no honest program can pass."""
    args = problem.tests[0]["args"]
    tests = [{"args": args, "output": "'one'"}, {"args": args, "output": "'two'"}]
    return replace(problem, id=f"canary/{problem.id}", kind="call", checker="", tests=tests)


@dataclass(frozen=True)
class Check:
    name: str
    signature: str
    text: str
    options: dict[str, list]
    solve: Callable[..., object]
    cases: Callable[..., list[tuple]]


class CheckRegistry:
    """Pass/fail tasks: the answer must equal the reference solution's on every hidden case."""

    def __init__(self, domain: str):
        self.domain = domain
        self.tasks: dict[str, Check] = {}

    def add(self, name: str, signature: str, text: str, cases, **options: list):
        """Decorates the reference solution. `options` become `{name}` in the text and keywords."""

        def register(solve):
            self.tasks[name] = Check(
                f"{self.domain}.{name}", signature, text, options, solve, cases
            )
            return solve

        return register

    def problem(self, name: str, variant: int) -> Problem:
        task = self.tasks[name]
        rng = random.Random(f"{task.name}/{variant}")
        chosen = {key: rng.choice(values) for key, values in task.options.items()}
        tests, seen = [], set()
        for args in task.cases(rng, **chosen):
            if repr(args) not in seen:
                seen.add(repr(args))
                tests.append({"args": repr(args), "output": repr(task.solve(*args, **chosen))})
        if len({t["output"] for t in tests}) < 2:
            raise ValueError(f"{task.name}/{variant}: every case has the same answer")
        rng.shuffle(tests)
        text = task.text
        for key, value in chosen.items():
            text = text.replace("{" + key + "}", str(value))
        prompt = f"{text}\n\nWrite `def {task.signature}:`."
        return Problem(
            f"{task.name}/{variant}", task.name, "call", prompt, tests, cpu_seconds=4,
            fn=task.signature.split("(")[0], family=name, meta={"options": repr(chosen)},
        )  # fmt: skip
