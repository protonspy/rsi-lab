"""Scores generated samples against the hidden tests.

`system` is what a user would get: the harness runs all samples on the public cases, and only the
best one there counts. Problems without public cases have no harness score.

python -m rsilab.evaluate --problems p.jsonl --samples samples.jsonl
"""

import argparse
import json
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

from rsilab.verify import Problem, extract_code, verify_many


def load_problems(path: Path) -> list[Problem]:
    with open(path, encoding="utf-8") as f:
        return [Problem(**json.loads(line)) for line in f]


def score(
    problems: list[Problem], samples: Path, workers: int = 10, harness: bool = True
) -> list[dict]:
    """One row per problem with a verdict per sample. Every sampled problem stays in the result."""
    by_id = {p.id: p for p in problems}
    with open(samples, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    jobs, trials = [], []
    for row in rows:
        problem = by_id[row["id"]]
        codes = [extract_code(text) for text in row["texts"]]
        jobs += [(problem, code) for code in codes]
        if harness and problem.public:
            trials += [(replace(problem, tests=problem.public), code) for code in codes]
    verdicts = iter(verify_many(jobs, workers))
    tried = iter(verify_many(trials, workers))
    result = []
    for row in rows:
        own = [next(verdicts) for _ in row["texts"]]
        public = (
            [next(tried).value for _ in row["texts"]] if harness and by_id[row["id"]].public else []
        )
        result.append(
            {
                "id": row["id"],
                "passed": [int(v.passed) for v in own],
                "value": [round(v.value, 6) for v in own],
                "reasons": [v.reason for v in own],
                "tests_passed": [v.tests_passed for v in own],
                "picked": public.index(max(public)) if public else None,
            }
        )
    return result


def value_matrix(path: Path) -> tuple[list[str], np.ndarray]:
    """Item ids and an item x sample matrix of values from a scores file."""
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    return [r["id"] for r in rows], np.array([r.get("value", r["passed"]) for r in rows], float)


def system_score(rows: list[dict]) -> float | None:
    picked = [r["value"][r["picked"]] for r in rows if r.get("picked") is not None]
    return round(100 * sum(picked) / len(picked), 2) if picked else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problems", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--no-harness", action="store_true", help="skip the public cases")
    args = parser.parse_args()
    start = time.monotonic()
    rows = score(load_problems(args.problems), args.samples, args.workers, not args.no_harness)
    seconds = time.monotonic() - start
    with open(args.samples.with_suffix(".scores.jsonl"), "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    passed = np.array([r["passed"] for r in rows], float)
    solved = passed.sum(1)
    value = np.array([r["value"] for r in rows], float)
    summary = {
        "items": len(rows),
        "samples_per_item": passed.shape[1],
        "mean_value": round(100 * value.mean(), 2),
        "best_of_n_value": round(100 * value.max(1).mean(), 2),
        "system": system_score(rows),
        "pass_at_1": round(100 * passed.mean(), 2),
        "pass_at_n": round(100 * (solved > 0).mean(), 2),
        "solved_sometimes": int(((solved > 0) & (solved < passed.shape[1])).sum()),
        "reasons": Counter(x for r in rows for x in r["reasons"]),
        "verify_seconds": round(seconds, 1),
    }
    args.samples.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
