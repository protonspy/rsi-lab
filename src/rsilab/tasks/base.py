"""What a generated task is, and how a domain module registers its tasks."""

import random
from collections import Counter
from collections.abc import Callable, Iterable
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
    rivals: Callable[[tuple], Iterable[object]] = lambda args: ()
    """More simple answers. Lazy or constant programs must not reach the best of these."""

    def reference(self, args: tuple) -> float:
        answers = [self.base(args), *self.rivals(args)]
        found = [x for x in (self.judge(args, a) for a in answers) if x is not None]
        if not found:
            raise ValueError(f"{self.name}: no reference method gave a valid answer")
        return max(found) if self.goal == "max" else min(found)


class Registry:
    """The graded tasks of one domain. Each task's name is also its judge's name."""

    def __init__(self, domain: str):
        self.domain = domain
        self.tasks: dict[str, Task] = {}

    def add(self, name, signature, text, make, judge, base, goal="min", rivals=None) -> None:
        full = f"{self.domain}.{name}"
        judges.judge(full)(judge)
        self.tasks[name] = Task(
            full, signature, text, make, judge, base, goal, rivals or (lambda args: ())
        )  # fmt: skip

    def problem(self, name: str, variant: int, cases: int = 3) -> Problem:
        """Variant k draws its own cases. The statement is the same for every variant."""
        task = self.tasks[name]
        rng = random.Random(f"{task.name}/{variant}")
        tests = [self._case(task, rng) for _ in range(cases)]
        public = [self._case(task, rng) for _ in range(2)]
        function = task.signature.split("(")[0]
        shown = ", ".join(map(shorten, task.make(random.Random(f"{task.name}/example"))))
        prompt = (
            f"{task.text}\n\nWrite `def {task.signature}:`. Example of a call, with long lists cut "
            f"short: `{function}({shown})`"
        )
        return Problem(
            f"{task.name}/{variant}", task.name, "score", prompt, tests, cpu_seconds=1,
            fn=function, checker=task.name, family=name, meta={"goal": task.goal}, public=public,
        )  # fmt: skip

    @staticmethod
    def _case(task: Task, rng: random.Random) -> dict:
        args = task.make(rng)
        reference = task.reference(args)
        if reference <= 0:
            raise ValueError(f"{task.name}: the reference must be positive")
        return {"args": repr(args), "reference": reference}


def shorten(value) -> str:
    """repr with lists cut to two items."""
    if isinstance(value, list):
        shown = [shorten(x) for x in value[:2]] + ["..."] * (len(value) > 2)
        return f"[{', '.join(shown)}]"
    if isinstance(value, tuple):
        return f"({', '.join(map(shorten, value))}{',' * (len(value) == 1)})"
    return repr(value)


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
        tests, seen, rare = [], set(), 0
        for attempt in range(12):
            if attempt >= 3 and rare >= 4:
                break
            for args in task.cases(rng, **chosen):
                if repr(args) not in seen:
                    seen.add(repr(args))
                    tests.append({"args": repr(args), "output": repr(task.solve(*args, **chosen))})
            rare = len(tests) - max(Counter(t["output"] for t in tests).values())
        if rare < 3:
            raise ValueError(f"{task.name}/{variant}: one answer fits nearly every case")
        rng.shuffle(tests)
        text = task.text
        for key, value in chosen.items():
            text = text.replace("{" + key + "}", str(value))
        function = task.signature.split("(")[0]
        # The shown cases are graded too: they are often the only ones that touch a rule.
        public = examples(tests)
        shown = "\n".join(f"{function}{_call(t['args'])} == {t['output']}" for t in public)
        prompt = f"{text}\n\nWrite `def {task.signature}:`. Examples:\n{shown}"
        return Problem(
            f"{task.name}/{variant}", task.name, "call", prompt, tests, cpu_seconds=4,
            fn=function, family=name, meta={"options": repr(chosen)}, public=public,
        )  # fmt: skip


def examples(tests: list[dict], count: int = 3, longest: int = 400) -> list[dict]:
    """Short cases to show, with different answers first; at least one, however long."""
    size = {id(t): len(t["args"]) + len(t["output"]) for t in tests}
    short = [t for t in tests if size[id(t)] <= longest]
    seen, fresh, repeated = set(), [], []
    for test in short or [min(tests, key=lambda t: size[id(t)])]:
        (repeated if test["output"] in seen else fresh).append(test)
        seen.add(test["output"])
    return (fresh + repeated)[:count]


def _call(args: str) -> str:
    return args[:-2] + ")" if args.endswith(",)") else args
