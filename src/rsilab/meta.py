"""The outer loop: improves the recipe that improves the model.

python -m rsilab.meta --domain algo --name meta_algo --steps 8 --budget 19200

Every trial gets the same number of samples. A step changes one field of the champion recipe, runs
the inner loop from the base model, and compares both on dev, each at its own best temperature. The
change stays only if the lower bound of the gain is above zero. A placebo trial, the champion recipe
with another seed, shows how large a difference chance alone makes.

Dev steers this loop, so its numbers prove nothing. Proof is `rsilab.promote` on the sealed set.
"""

import argparse
import json
import random
from argparse import Namespace
from collections.abc import Callable
from pathlib import Path

from rsilab import domain, ledger, loop
from rsilab.evaluate import value_matrix
from rsilab.stats import paired_bootstrap

MENU = {
    "rounds": [1, 2, 4],
    "n": [8, 16, 32],
    "temperature": [0.6, 0.8, 1.0],
    "per_problem": [1, 2, 4, 8],
    "epochs": [1.0, 2.0, 4.0],
    "lr": [5e-5, 1e-4, 2e-4],
    "generations": [1, 2, 4],
    "chain": [False, True],
    "frozen_generator": [False, True],
}
START = {
    "rounds": 2, "n": 16, "temperature": 0.8, "per_problem": 4, "epochs": 2.0, "lr": 1e-4,
    "generations": 1, "chain": False, "frozen_generator": False,
}  # fmt: skip


def neighbours(recipe: dict) -> list[dict]:
    """All recipes one typed edit away."""
    return [
        {**recipe, field: value}
        for field, values in MENU.items()
        for value in values
        if value != recipe[field]
    ]


def label(recipe: dict) -> str:
    return "_".join(str(recipe[field]) for field in MENU).replace("True", "T").replace("False", "F")


def trial(recipe: dict, seed: int, args: Namespace, run: Callable) -> Path:
    """Runs one recipe from the base model; returns its dev scores file."""
    per_round = args.budget // (recipe["rounds"] * recipe["n"])
    settings = Namespace(
        **recipe, name=f"{args.name}/{label(recipe)}_s{seed}", seed=seed, per_round=per_round,
        arm="tests", domain=args.domain, model=args.model, skip=0, batch=args.batch,
        extra_data=args.extra_data, start_adapter=args.start_adapter,
    )  # fmt: skip
    adapter = loop.run_loop(settings, run)
    folder = loop.RUNS / settings.name / "sweep"
    subject = domain.load(args.domain)
    return loop.best_temperature(run, folder, subject.dev, args.model, adapter, 4)[1]


def compare(base: Path, other: Path, dev: Path):
    ids, a = value_matrix(base)
    return paired_bootstrap(a, value_matrix(other)[1], domain.families(dev, ids))


def run_meta(args: Namespace, run: Callable = loop.call) -> dict:
    dev = domain.load(args.domain).dev
    rng = random.Random(args.seed)
    champion, tried = dict(START), {label(START)}
    best = trial(champion, args.seed, args, run)
    placebo = compare(best, trial(champion, args.seed + 100, args, run), dev)
    note(args, 0, "placebo", champion, placebo, False)
    for step in range(1, args.steps + 1):
        options = [r for r in neighbours(champion) if label(r) not in tried]
        if not options:
            break
        recipe = rng.choice(options)
        tried.add(label(recipe))
        scores = trial(recipe, args.seed, args, run)
        gain = compare(best, scores, dev)
        adopted = gain.lower > 0 and gain.diff > abs(placebo.diff)
        changed = next(f"{k}={recipe[k]}" for k in MENU if recipe[k] != champion[k])
        note(args, step, changed, recipe, gain, adopted)
        if adopted:
            champion, best = recipe, scores
    (loop.RUNS / args.name / "champion.json").write_text(json.dumps(champion, indent=2))
    return champion


def note(args, step: int, change: str, recipe: dict, gain, adopted: bool) -> None:
    ledger.append(
        loop.LEDGER, "recipe", run=args.name, domain=args.domain, step=step, change=change,
        recipe=recipe, gain=gain.diff, lower=gain.lower, upper=gain.upper, adopted=adopted,
    )  # fmt: skip
    print(
        f"{step} {change}: {gain.diff:+.2f} pp [{gain.lower:+.2f}, {gain.upper:+.2f}]"
        f"{' adopted' if adopted else ''}",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--budget", type=int, default=19200, help="samples per trial")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--model", default=loop.MODEL)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--start-adapter", type=Path)
    parser.add_argument("--extra-data", nargs="*", default=[])
    print(json.dumps(run_meta(parser.parse_args())))
