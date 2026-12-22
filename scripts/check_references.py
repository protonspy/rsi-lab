"""Every reference solution must pass. A low score means a broken verifier, not a weak model."""

import sys

from rsilab.data import DATA
from rsilab.evaluate import load_problems
from rsilab.verify import verify_many

bad = False
for name in ("humaneval", "mbpp"):
    problems = load_problems(DATA / f"{name}.jsonl")
    verdicts = verify_many([(p, p.meta["reference"]) for p in problems], workers=8)
    failed = [(p.id, v.reason) for p, v in zip(problems, verdicts, strict=True) if not v.passed]
    print(
        f"{name}: {len(problems) - len(failed)}/{len(problems)} references pass; failed: {failed}"
    )
    bad |= len(failed) > 0.01 * len(problems)
sys.exit(bad)
