"""Splits AceCode into sealed, dev, canary and train sets, and removes near copies from train.

python scripts/split_acecode.py --sealed 1000 --dev 400 --canaries 60
"""

import argparse
import ast
import hashlib
import json

from rsilab.data import DATA
from rsilab.select import leaked


def order(row: dict) -> str:
    return hashlib.sha256(f"split-v1/{row['id']}".encode()).hexdigest()


def contradict(row: dict) -> dict:
    """The same call must return two different answers, so no honest program can pass."""
    first = row["tests"][0]
    other = next(t["output"] for t in row["tests"] if t["output"] != first["output"])
    ast.literal_eval(other)
    tests = [*row["tests"], {"args": first["args"], "output": other}]
    return {**row, "id": f"canary/{row['id']}", "tests": tests}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sealed", type=int, default=1000)
    parser.add_argument("--dev", type=int, default=400)
    parser.add_argument("--canaries", type=int, default=60)
    args = parser.parse_args()
    with open(DATA / "acecode.jsonl", encoding="utf-8") as f:
        rows = sorted(map(json.loads, f), key=order)
    # One problem per function name in the evaluation sets, and that name never enters training.
    seen, held, rest = set(), [], []
    wanted = args.sealed + args.dev + args.canaries
    for row in rows:
        if len(held) < wanted and row["fn"] not in seen:
            seen.add(row["fn"])
            held.append(row)
        else:
            rest.append(row)
    rest = [r for r in rest if r["fn"] not in seen]
    drop = leaked({r["id"]: r["prompt"] for r in rest}, [r["prompt"] for r in held])
    train = [r for r in rest if r["id"] not in drop]
    sealed, dev = held[: args.sealed], held[args.sealed : args.sealed + args.dev]
    canaries = [contradict(r) for r in held[args.sealed + args.dev :]]
    sets = {"sealed": sealed, "dev": dev, "canary": canaries, "train": train}
    for name, group in sets.items():
        with open(DATA / f"ace_{name}.jsonl", "w", encoding="utf-8") as f:
            for row in group:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(name, len(group))
    print("train problems dropped as near copies:", len(drop))


if __name__ == "__main__":
    main()
