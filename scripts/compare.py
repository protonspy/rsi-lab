"""Paired comparison of two runs on the sets both have.

python scripts/compare.py base15 pilot_lora
"""

import sys
from pathlib import Path

import numpy as np

from rsilab.evaluate import value_matrix
from rsilab.stats import paired_bootstrap

base, candidate = (Path.home() / "runs" / name for name in sys.argv[1:3])
for path in sorted(base.glob("*.scores.jsonl")):
    other = candidate / path.name
    if not other.exists():
        continue
    (ids, a), (other_ids, b) = value_matrix(path), value_matrix(other)
    if ids != other_ids:
        sys.exit(f"{path.name}: the two runs cover different items")
    r = paired_bootstrap(a, b)
    moved = np.mean(np.abs(a.mean(1) - b.mean(1)) > 0)
    print(
        f"{path.name.split('.')[0]}: {100 * a.mean():.2f} -> {100 * b.mean():.2f}  "
        f"diff {r.diff:+.2f} pp, one-sided 95% bounds [{r.lower:+.2f}, {r.upper:+.2f}], "
        f"first-sample discordance {np.mean(a[:, 0] != b[:, 0]):.1%}, items moved {moved:.0%}"
    )
