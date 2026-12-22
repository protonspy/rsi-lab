"""Builds the problem files of a generated domain.

python scripts/build_tasks.py algo drone cyber

Whole groups of families go to one side: a sealed task never has a sibling in training. The `known`
set has fresh cases of the training families: "learned these tasks" against "learned the craft".
"""

import argparse
import hashlib
import importlib
import json
from dataclasses import asdict

from rsilab.data import DATA
from rsilab.select import leaked
from rsilab.tasks.base import canary

SHARES = {"sealed": 0.35, "dev": 0.15}
VARIANTS = {"sealed": 6, "dev": 6, "known": 3, "train": 60}


def split(domain: str, names: list[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for name in names:
        groups.setdefault(name.split("_")[0], []).append(name)
    order = sorted(
        groups, key=lambda g: hashlib.sha256(f"split-v1/{domain}/{g}".encode()).hexdigest()
    )
    sides: dict[str, list[str]] = {"sealed": [], "dev": [], "train": []}
    for group in order:
        side = next((s for s, x in SHARES.items() if len(sides[s]) < x * len(names)), "train")
        sides[side] += groups[group]
    return sides


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("domains", nargs="+")
    for domain in parser.parse_args().domains:
        registry = importlib.import_module(f"rsilab.tasks.{domain}").tasks
        sides = split(domain, list(registry.tasks))
        sides["known"] = sides["train"]
        first = {"sealed": 1000, "dev": 2000, "known": 3000, "train": 0}
        sets = {
            side: [
                registry.problem(name, first[side] + variant)
                for variant in range(VARIANTS[side])
                for name in names
            ]
            for side, names in sides.items()
        }
        sets["canary"] = [canary(p) for p in sets["dev"]]
        held = {p.family: p.prompt for p in sets["sealed"] + sets["dev"]}
        shared = leaked({p.family: p.prompt for p in sets["train"]}, list(held.values()))
        if shared:
            raise SystemExit(f"{domain}: training statements too close to held-out ones: {shared}")
        for side, problems in sets.items():
            with open(DATA / f"{domain}_{side}.jsonl", "w", encoding="utf-8") as f:
                for problem in problems:
                    f.write(json.dumps(asdict(problem), ensure_ascii=False) + "\n")
            print(
                domain,
                side,
                len(problems),
                "problems",
                len({p.family for p in problems}),
                "families",
            )


if __name__ == "__main__":
    main()
