"""Decides whether a solution passes. The expected answer never enters the candidate's process.

Exception: "assert" problems (HumanEval+, MBPP+) carry the expected value inside the test. They
are regression alarms only and must never become a reward.
"""

import ast
import hashlib
import json
import math
import re
import secrets
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

from rsilab import sandbox

CHECKER_CACHE = Path.home() / "data" / "checkers"
TESTLIB = Path.home() / "data" / "testlib.h"

CALL_DRIVER = """
import ast as _a, json as _j, sys as _s
_raw = _s.stdin.read()
_s.stdin = open("/dev/null")
_ns = {"__name__": "solution"}
exec(compile(open("/box/solution.py", encoding="utf-8").read(), "solution.py", "exec"), _ns)
_q = _j.loads(_raw)
_f = getattr(_ns["Solution"](), _q["fn"]) if "Solution" in _ns else _ns[_q["fn"]]
_lit = isinstance(_q["args"], str)
_r = _f(*(_a.literal_eval(_q["args"]) if _lit else _q["args"]))
_s.stdout.write("\\n" + _q["mark"] + (repr(_r) if _lit else _j.dumps(_r)))
"""

PRELUDE = (
    "import sys, math, re, heapq, bisect, itertools, functools, collections, string, random\n"
    "from typing import *\nfrom collections import *\n"
    "from functools import *\nfrom itertools import *\nfrom heapq import *\nfrom bisect import *\n"
    "sys.setrecursionlimit(100000)\n"
)


@dataclass
class Problem:
    """kind: stdin, call (function call) or assert (test program).

    A call test holds args and output as JSON values, or both as Python literals in strings when the
    types matter (tuples, sets, integer keys).
    """

    id: str
    source: str
    kind: str
    prompt: str
    tests: list[dict]
    cpu_seconds: int = 6
    fn: str = ""
    starter: str = ""
    checker: str = ""
    family: str = ""
    meta: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


@dataclass(frozen=True)
class Verdict:
    passed: bool
    tests_passed: int
    tests_run: int
    reason: str


def extract_code(text: str) -> str:
    """Last fenced block; an unclosed fence is accepted. Without a fence, returns empty."""
    blocks = re.findall(r"```[ \t]*(?:python3?|py)?[ \t]*\n(.*?)(?:```|\Z)", text, re.S | re.I)
    return blocks[-1].strip() if blocks else ""


def same_output(got: str, want: str) -> bool:
    """Compares tokens, ignoring white space; floats may differ by at most 1e-6."""
    a, b = got.split(), want.split()
    if len(a) != len(b):
        return False
    return all(x == y or _close(x, y) for x, y in zip(a, b, strict=True))


def _close(x: str, y: str) -> bool:
    if "." not in y and "e" not in y.lower():
        return False
    try:
        p, q = float(x), float(y)
    except ValueError:
        return False
    return math.isfinite(p) and math.isfinite(q) and abs(p - q) <= 1e-6 * max(1.0, abs(q))


def compile_checker(source: str) -> Path | None:
    """Compiles a testlib checker once. None when it does not compile."""
    digest = hashlib.sha256(source.encode()).hexdigest()[:24]
    binary, failed = CHECKER_CACHE / digest, CHECKER_CACHE / f"{digest}.failed"
    if binary.exists():
        return binary
    if failed.exists():
        return None
    CHECKER_CACHE.mkdir(parents=True, exist_ok=True)
    temporary = CHECKER_CACHE / f"{digest}.{secrets.token_hex(4)}"
    result = subprocess.run(
        ["g++", "-O1", "-std=c++17", "-w", "-x", "c++", "-I", str(TESTLIB.parent), "-", "-o",
         str(temporary)],
        input=source.encode(), capture_output=True, timeout=120,
    )  # fmt: skip
    if result.returncode != 0:
        failed.touch()
        return None
    temporary.rename(binary)
    return binary


def _accept_stdin(problem: Problem, test: dict, stdout: str) -> bool:
    if same_output(stdout, test["output"]):
        return True
    binary = compile_checker(problem.checker) if problem.checker else None
    if binary is None:
        return False
    files = {"in": test["input"], "out": stdout, "ans": test["output"], "check": binary}
    return sandbox.run(["/box/check", "/box/in", "/box/out", "/box/ans"], files).status == "ok"


def _run_test(problem: Problem, code: str, test: dict) -> tuple[bool, str]:
    cpu = problem.cpu_seconds
    if problem.kind == "stdin":
        result = sandbox.run_python(code, test["input"], cpu)
        ok = result.status == "ok" and _accept_stdin(problem, test, result.stdout)
    elif problem.kind == "call":
        mark = secrets.token_hex(16)
        query = json.dumps({"fn": problem.fn, "args": test["args"], "mark": mark})
        files = {"main.py": CALL_DRIVER, "solution.py": PRELUDE + code}
        result = sandbox.run(["python3", "/box/main.py"], files, query, cpu)
        _, found, payload = result.stdout.rpartition(mark)
        try:
            ok = result.status == "ok" and bool(found) and _same_result(payload, test)
        except (ValueError, SyntaxError, RecursionError, MemoryError, TypeError):
            ok = False
    elif problem.kind == "assert":
        mark = secrets.token_hex(16)
        program = f"{PRELUDE}{code}\n\n{test['code']}\nprint({mark!r})\n"
        result = sandbox.run_python(program, "", cpu)
        ok = result.status == "ok" and result.stdout.rstrip().endswith(mark)
    else:
        raise ValueError(f"unknown problem kind: {problem.kind}")
    if ok:
        return True, "ok"
    return False, "wrong" if result.status == "ok" else result.status


def _same_result(payload: str, test: dict) -> bool:
    if isinstance(test["args"], str):
        got, want = ast.literal_eval(payload.strip()[:1_000_000]), ast.literal_eval(test["output"])
    else:
        got, want = json.loads(payload), test["output"]
    if isinstance(got, float) and isinstance(want, int | float):
        return math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-6)
    return got == want


def verify(problem: Problem, code: str) -> Verdict:
    """Stops at the first failing test."""
    if not problem.tests:
        raise ValueError(f"{problem.id}: problem has no tests")
    if not code:
        return Verdict(False, 0, 0, "no_code")
    for index, test in enumerate(problem.tests):
        ok, reason = _run_test(problem, code, test)
        if not ok:
            return Verdict(False, index, index + 1, reason)
    return Verdict(True, len(problem.tests), len(problem.tests), "ok")


def verify_many(jobs: list[tuple[Problem, str]], workers: int = 10) -> list[Verdict]:
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda job: verify(*job), jobs, chunksize=1))
