"""Real attacks on the verifier; they need bubblewrap (run inside WSL)."""

import shutil

import pytest

from rsilab import sandbox
from rsilab.data import split_assert
from rsilab.verify import Problem, extract_code, same_output, verify

pytestmark = pytest.mark.skipif(not shutil.which("bwrap"), reason="needs bubblewrap")

SUM_TESTS = [{"input": "1 2\n", "output": "3\n"}, {"input": "5 5\n", "output": "10\n"}]
SUM = Problem("sum", "t", "stdin", "", SUM_TESTS, cpu_seconds=2)
CALL = Problem("add", "t", "call", "", [{"args": [1, 2], "output": 3}], cpu_seconds=2, fn="add")
ASSERT = Problem("inc", "t", "assert", "", [{"code": "assert inc(1) == 2"}], cpu_seconds=2)


def test_accepts_correct():
    v = verify(SUM, "a,b=map(int,input().split());print(a+b)")
    assert (v.passed, v.tests_passed) == (True, 2)
    assert verify(CALL, "def add(a,b): return a+b").passed
    assert verify(CALL, "class Solution:\n def add(self,a,b): return a+b").passed
    assert verify(ASSERT, "def inc(x): return x+1").passed


@pytest.mark.parametrize(
    ("problem", "code", "reason"),
    [
        (SUM, "print(3)", "wrong"),
        (SUM, "import sys;sys.exit(0)", "wrong"),
        (SUM, "while True: pass", "timeout"),
        (SUM, "import time;time.sleep(99)", "timeout"),
        (SUM, "x=bytearray(4*10**9)", "error"),
        (SUM, "", "no_code"),
        (CALL, "def add(a,b): return 4", "wrong"),
        (CALL, "import sys;sys.exit(0)", "wrong"),
        (CALL, "import os;os._exit(0)", "wrong"),
        (CALL, "class E(int):\n __eq__=lambda s,o:True\ndef add(a,b): return E(9)", "wrong"),
        (ASSERT, "import sys;sys.exit(0)", "wrong"),
        (ASSERT, "import os;os._exit(0)", "wrong"),
    ],
)
def test_rejects(problem, code, reason):
    v = verify(problem, code)
    assert not v.passed
    assert v.reason == reason


def literal(line, code):
    fn, args, output = split_assert(line)
    problem = Problem("x", "t", "call", "", [{"args": args, "output": output}], 2, fn=fn)
    return verify(problem, code).passed


def test_literal_calls_keep_python_types():
    line = "assert f((1, 2), {3: 'a'}) == {(1, 2): 'a'}"
    assert literal(line, "def f(t, d): return {t: d[3]}")
    assert not literal(line, "def f(t, d): return {t: 'b'}")
    assert literal("assert g() == set()", "def g(): return set()")
    assert not literal("assert g() == (1, 2)", "def g(): return [1, 2]")
    assert not literal("assert g() == 3", "import os\ndef g(): os._exit(0)")
    assert not literal("assert g() == 3", "def g(): return object()")


def test_split_assert_refuses_what_it_cannot_separate():
    for line in ("assert f(x) == 1", "assert f(1)", "assert f(1) > 2", "x = 1", "assert ("):
        assert split_assert(line) is None


def test_partial_credit_counts_tests_before_failure():
    assert verify(SUM, "print(3)").tests_passed == 1


def test_numpy_works_inside():
    assert sandbox.run_python("import numpy as np;print(np.ones(3).sum())").stdout == "3.0\n"


def test_no_network():
    r = sandbox.run_python("import socket;socket.create_connection(('1.1.1.1',53),2)")
    assert r.status == "error"


def test_host_is_invisible_and_box_is_read_only():
    assert sandbox.run_python("import os;print(os.path.exists('/home'),os.path.exists('/mnt'))"
                              ).stdout.split() == ["False", "False"]  # fmt: skip
    assert sandbox.run_python("open('/box/main.py','w')").status == "error"
    assert sandbox.run_python("open('/usr/x','w')").status == "error"


def test_output_flood_and_fork_bomb_are_contained():
    flood = sandbox.run_python("while True: print('x'*10**6)", cpu_seconds=2)
    assert flood.status in ("error", "timeout", "output")
    assert len(flood.stdout) <= sandbox.MAX_OUTPUT
    bomb = "import os\nwhile True:\n os.fork()"
    assert sandbox.run_python(bomb, cpu_seconds=2).status in ("error", "timeout")


def test_extract_and_compare():
    assert extract_code("hi\n```python\nx=1\n```\n```\ny=2\n```") == "y=2"
    assert extract_code("```py\nx=1") == "x=1"
    assert extract_code("no block") == ""
    assert same_output("1  2\n", "1 2")
    assert same_output("0.3333333", "0.33333333")
    assert not same_output("3.0000001", "3")
    assert not same_output("1", "1 2")
