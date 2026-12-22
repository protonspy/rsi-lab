"""Measures the verifier on human Python submissions labelled right or wrong by the judges.

False accept: wrong code we pass (would be rewarded). False reject: right code we fail.
python scripts/calibrate_verifier.py --shards 2 --per-problem 2
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from rsilab.data import DATA, _parquet
from rsilab.evaluate import load_problems
from rsilab.verify import verify_many

PYTHON = {"python3", "py3", "python 3", "python"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shards", type=int, default=2)
    parser.add_argument("--per-problem", type=int, default=2)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    problems = {p.id: p for p in load_problems(DATA / "codecontests.jsonl")}
    jobs, labels, languages = [], [], Counter()
    for shard in range(args.shards):
        file = _parquet(
            "ByteDance-Seed/Code-Contests-Plus", f"ccplus_1x/part-{shard:05d}-of-00020.parquet"
        )
        columns = ["id", "source", "correct_submissions", "incorrect_submissions"]
        for batch in file.iter_batches(8, columns=columns):
            for row in batch.to_pylist():
                problem = problems.get(f"cc/{row['source']}/{row['id']}")
                if problem is None:
                    continue
                for right in (True, False):
                    group = row["correct_submissions" if right else "incorrect_submissions"] or []
                    languages.update(s["language"] for s in group)
                    chosen = [s for s in group if str(s["language"]).lower() in PYTHON]
                    for submission in chosen[: args.per_problem]:
                        jobs.append((problem, submission["code"]))
                        labels.append(right)
    verdicts = verify_many(jobs, args.workers)
    result = {"languages": languages.most_common(8)}
    for right, name in ((True, "correct"), (False, "incorrect")):
        own = [v for v, label in zip(verdicts, labels, strict=True) if label == right]
        result[name] = {
            "submissions": len(own),
            "accepted_pct": round(100 * sum(v.passed for v in own) / max(1, len(own)), 2),
            "reasons": Counter(v.reason for v in own),
        }
    failures = [
        {"id": job[0].id, "reason": v.reason, "test": v.tests_run}
        for job, v, label in zip(jobs, verdicts, labels, strict=True)
        if label != v.passed
    ]
    (Path.home() / "runs" / "calibration.json").write_text(
        json.dumps({**result, "disagreements": failures}, indent=2)
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
