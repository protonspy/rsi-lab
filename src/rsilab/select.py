"""Turns verified samples into fine-tuning data, with the control arms of hypothesis H2.

One rule for every domain: learn from answers that beat the model's own average on that problem.
With pass/fail checks this keeps the passes of problems solved sometimes; with graded checks it
keeps the better half. Always solved teaches nothing, never solved has nothing to teach with.
Problems with the same statement and different hidden cases compete in one pool.

python -m rsilab.select --problems p.jsonl --samples s.jsonl --out sft.jsonl --arm tests
Arms: tests (hidden check says better), random (same count per problem, verdict ignored),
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
    texts: list[str], values: list[float], arm: str, per_problem: int, rng: random.Random
) -> list[str]:
    """Distinct codes for one problem. Control arms take as many as the tests arm would."""
    codes = [extract_code(t) for t in texts]
    average = sum(values) / len(values)
    better = [
        (v, rng.random(), c) for v, c in zip(values, codes, strict=True) if v > average + 1e-9
    ]
    accepted = _distinct([c for _, _, c in sorted(better, reverse=True)])
    wanted = min(len(accepted), per_problem)
    if arm == "tests":
        return accepted[:wanted]
    if arm == "random":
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
        scores = {row["id"]: row.get("value", row["passed"]) for row in map(json.loads, f)}

    pools: dict[str, list[dict]] = {}
    for sample in samples:
        if sample["id"] not in drop:
            pools.setdefault(user_message(problems[sample["id"]]), []).append(sample)
    rng, rows, used = random.Random(args.seed), [], 0
    for prompt, pool in pools.items():
        texts = [text for sample in pool for text in sample["texts"]]
        values = [value for sample in pool for value in scores[sample["id"]]]
        chosen = choose(texts, values, args.arm, args.per_problem * len(pool), rng)
        used += bool(chosen)
        for code in chosen:
            rows.append({"id": pool[0]["id"], "prompt": prompt, "completion": _fence(code)})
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
