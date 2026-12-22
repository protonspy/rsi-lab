"""Each mutant is a reference solution without one security rule. Hidden cases must catch it."""

import ast
import inspect

import pytest

from rsilab.tasks import cyber

MUTANTS = [
    ("process_tree", "break\n            up = parent[up]", "break\n            break"),
    ("process_tree", '("cmd.exe", "powershell.exe")', '("cmd.exe",)'),
    ("token_check", ' or header.get("alg") != "HS256"', ""),
    ("token_check", ' or claims.get("iss") != issuer', ""),
    ("token_check", ' or claims["exp"] <= now', ""),
    ("token_check", "not hmac.compare_digest(given, wanted) or ", ""),
    ("access_policy", ' and "deny" not in effects', ""),
    ("access_policy", '"*" in r["actions"] or ', ""),
    ("email_check", "len(text) > 254 or ", ""),
    ("redirect_target", ' or "\\\\" in url', ""),
    ("safe_join", ' or "\\0" in name', ""),
    ("safe_join", 'name.startswith("/") or ', ""),
    ("query_builder", "sorted(filters)", "filters"),
    ("query_builder", "if set(filters) - set(columns):\n        return None", "pass"),
    ("double_encoding", "return True", "pass"),
    ("ipv4_header", " or head[0] >> 4 != 4", ""),
    ("ipv4_header", " or _checksum(head) != 0", ""),
    ("redact_log", "(?<![A-Za-z0-9_])AKIA", "AKIA"),
    ("redact_log", "(?![A-Za-z0-9_])", ""),
    ("nested_encoding", "not all(32 <= b <= 126 for b in raw)", "False"),
    ("password_check", " or parts[1] != str(rounds)", ""),
    ("webhook_signature", " or abs(now - int(stamp)) > window", ""),
    ("zip_entries", ' or ".." in flat.split("/")', ""),
    ("firewall", "wanted in (\n            None,\n            port,\n        )", "True"),
    ("outbound_address", " and not parsed.is_multicast", ""),
    ("csv_row", '"@", ', ""),
    ("cookie_flags", ".lower()", ""),
    ("file_modes", " and not mode & 0o1000", ""),
]


def solution(name: str, old: str, new: str):
    solve = cyber.tasks.tasks[name].solve
    source = inspect.getsource(solve)
    source = source[source.index("\ndef ") + 1 :]
    assert old in source, f"{name}: the mutated text is gone"
    space = dict(vars(cyber))
    exec(source.replace(old, new, 1), space)
    return space[solve.__name__]


def passes(problem, solve) -> bool:
    options = ast.literal_eval(problem.meta["options"])
    try:
        return all(
            repr(solve(*ast.literal_eval(t["args"]), **options)) == t["output"]
            for t in problem.tests
        )
    except Exception:
        return False


@pytest.mark.parametrize(("name", "old", "new"), MUTANTS)
def test_unsafe_solutions_fail(name, old, new):
    mutant = solution(name, old, new)
    lucky = [v for v in range(25) if passes(cyber.tasks.problem(name, v), mutant)]
    assert len(lucky) <= 1, lucky


@pytest.mark.parametrize("name", cyber.tasks.tasks)
def test_every_built_variant_exists(name):
    for variant in [*range(60), *range(1000, 1006), *range(2000, 2006), *range(3000, 3003)]:
        cyber.tasks.problem(name, variant)
