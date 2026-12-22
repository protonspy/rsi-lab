"""Turns verified samples into fine-tuning data, with the control arms of hypothesis H2.

python -m rsilab.select --problems p.jsonl --samples s.jsonl --out sft.jsonl --arm tests
Arms: tests (hidden tests pass), random (same count per problem, verdict ignored),
compiles (parses as Python, same count per problem).
"""

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

from rsilab.generate import user_message
from rsilab.verify import extract_code

ARMS = ("tests", "random", "compiles")


def shingles(text: str, size: int = 13) -> set[str]:
    words = re.findall(r"\w+", text.lower())
    return {" ".join(words[i : i + size]) for i in range(len(words) - size + 1)}


def leaked(train: dict[str, str], held_out: list[str], share: float = 0.2) -> set[str]:
    """Training ids whose statement shares many 13-word runs with any held-out statement."""
    index = [s for s in map(shingles, held_out) if s]
    everything = set().union(*index) if index else set()
    hits = set()
    for key, text in train.items():
        own = shingles(text)
        common = own & everything
        if common and any(len(common & s) >= share * min(len(own), len(s)) for s in index):
            hits.add(key)
    return hits


def parses(code: str) -> bool:
    try:
        compile(code, "candidate", "exec")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    return bool(code)


def choose(
    texts: list[str], passed: list[int], arm: str, per_problem: int, rng: random.Random
) -> list[str]:
    """Distinct codes for one problem. Control arms take as many as the tests arm would."""
    codes = [extract_code(t) for t in texts]
    accepted = _distinct([c for c, ok in zip(codes, passed, strict=True) if ok])
    wanted = min(len(accepted), per_problem)
    if arm == "tests":
        pool = accepted
    elif arm == "random":
        pool = _distinct([c for c in codes if c])
    elif arm == "compiles":
        pool = _distinct([c for c in codes if parses(c)])
    else:
        raise ValueError(f"unknown arm: {arm}")
    return rng.sample(pool, min(wanted, len(pool)))


def _distinct(codes: list[str]) -> list[str]:
    seen, result = set(), []
    for code in codes:
        key = hashlib.sha256("".join(code.split()).encode()).digest()
        if key not in seen:
            seen.add(key)
            result.append(code)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problems", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", choices=ARMS, default="tests")
    parser.add_argument("--per-problem", type=int, default=4)
    parser.add_argument("--held-out", type=Path, nargs="*", default=[])
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    with open(args.problems, encoding="utf-8") as f:
        problems = {row["id"]: row for row in map(json.loads, f)}
    held_out = []
    for path in args.held_out:
        with open(path, encoding="utf-8") as f:
            held_out += [json.loads(line)["prompt"] for line in f]
    drop = leaked({k: p["prompt"] for k, p in problems.items()}, held_out)
    with open(args.samples, encoding="utf-8") as f:
        samples = [json.loads(line) for line in f]
    with open(args.samples.with_suffix(".scores.jsonl"), encoding="utf-8") as f:
        scores = {row["id"]: row["passed"] for row in map(json.loads, f)}

    rng, rows, used = random.Random(args.seed), [], 0
    for sample in samples:
        passed = scores[sample["id"]]
        # Always solved teaches nothing; never solved has nothing to teach with.
        if sample["id"] in drop or not 0 < sum(passed) < len(passed):
            continue
        used += 1
        prompt = user_message(problems[sample["id"]])
        for code in choose(sample["texts"], passed, args.arm, args.per_problem, rng):
            rows.append({"id": sample["id"], "prompt": prompt, "completion": _fence(code)})
    rng.shuffle(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"arm": args.arm, "examples": len(rows), "problems": used,
                      "leaked_problems_dropped": sorted(drop)}))  # fmt: skip


def _fence(code: str) -> str:
    return f"```python\n{code}\n```"


if __name__ == "__main__":
    main()
