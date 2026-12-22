"""Paired comparison of two runs on the sets both have, resampling whole families.

python scripts/compare.py base15 pilot_lora
python scripts/compare.py resample_1.5B evolve_1.5B --system
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from rsilab.domain import DATA, families
from rsilab.evaluate import value_matrix
from rsilab.stats import paired_bootstrap


def picked(path: Path) -> tuple[list[str], np.ndarray]:
    """What the harness would hand in: the best sample on the public cases."""
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    return [r["id"] for r in rows], np.array([[r["value"][r["picked"]]] for r in rows], float)


parser = argparse.ArgumentParser()
parser.add_argument("base")
parser.add_argument("candidate")
parser.add_argument("--system", action="store_true", help="score the harness pick, not the mean")
args = parser.parse_args()
base, candidate = (Path.home() / "runs" / name for name in (args.base, args.candidate))
read = picked if args.system else value_matrix
for path in sorted(base.glob("*.scores.jsonl")):
    other, name = candidate / path.name, path.name.split(".")[0]
    if not other.exists():
        continue
    (ids, a), (other_ids, b) = read(path), read(other)
    if ids != other_ids:
        sys.exit(f"{path.name}: the two runs cover different items")
    groups = families(DATA / f"{name}.jsonl", ids)
    r = paired_bootstrap(a, b, groups)
    print(
        f"{name}: {100 * a.mean():.2f} -> {100 * b.mean():.2f}  diff {r.diff:+.2f} pp, one-sided "
        f"95% bounds [{r.lower:+.2f}, {r.upper:+.2f}], {len(ids)} items in {r.clusters} families"
    )
