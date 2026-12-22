"""Compares runs on dev, each at its own best temperature. The first run is the reference.

python scripts/sweep.py code base h2_tests_s0/round3 h2_random_s0/round3
"""

import argparse
from pathlib import Path

from rsilab import domain
from rsilab.evaluate import value_matrix
from rsilab.loop import HEATS, MODEL, RUNS, best_temperature, call
from rsilab.stats import paired_bootstrap

parser = argparse.ArgumentParser()
parser.add_argument("domain")
parser.add_argument("runs", nargs="+", help="'base' or <run>/round<k>")
parser.add_argument("--model", default=MODEL)
parser.add_argument("--n", type=int, default=4)
args = parser.parse_args()
dev = domain.load(args.domain).dev


def scores(folder: Path, heat: float):
    return value_matrix(folder / f"dev_t{heat}.scores.jsonl")


reference = None
for run in args.runs:
    adapter = None if run == "base" else RUNS / run / "adapter"
    short = args.model.split("/")[-1]
    folder = RUNS / "sweep" / args.domain / short / run.replace("/", "_")
    heat, _ = best_temperature(call, folder, dev, args.model, adapter, args.n)
    ids, best = scores(folder, heat)
    curve = "  ".join(
        f"{h}: {100 * m.mean():.1f}/{100 * m.max(1).mean():.1f}"
        for h in HEATS
        for m in [scores(folder, h)[1]]
    )
    print(f"{run}\n  mean/best of {args.n} by temperature  {curve}")
    if reference is None:
        reference = best
        continue
    r = paired_bootstrap(reference, best, domain.families(dev, ids))
    print(f"  at {heat}: {r.diff:+.2f} pp [{r.lower:+.2f}, {r.upper:+.2f}] against {args.runs[0]}")
