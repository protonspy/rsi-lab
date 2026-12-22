"""The self-training loop: generate, verify, select, train, evaluate, repeat.

python -m rsilab.loop --domain code --name h2_tests_s0 --arm tests --rounds 5

Each stage runs in its own process and leaves a file behind, so an interrupted run continues where
it stopped. The loop sees the dev set only. The sealed set belongs to `rsilab.promote`.
"""

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from rsilab import domain, ledger
from rsilab.evaluate import value_matrix

HOME = Path.home()
RUNS = HOME / "runs"
LEDGER = RUNS / "ledger.jsonl"
MODEL = "Qwen/Qwen2.5-Coder-0.5B-Instruct"

Call = Callable[..., None]


def call(module: str, log: Path, *arguments: object) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        done = subprocess.run(
            [sys.executable, "-m", f"rsilab.{module}", *map(str, arguments)],
            stdout=f, stderr=subprocess.STDOUT,
        )  # fmt: skip
    if done.returncode:
        tail = log.read_text(encoding="utf-8", errors="replace")[-1500:]
        raise RuntimeError(f"{module} failed, see {log}\n{tail}")


def sample(
    run: Call,
    folder: Path,
    sets: dict[str, Path],
    model: str,
    adapter: Path | None,
    *extra: object,
    module: str = "generate",
    harness: bool = True,
) -> dict[str, Path]:
    """Generates and scores each set once; returns the samples file per set."""
    files = {name: folder / f"{name}.jsonl" for name in sets}
    todo = [n for n, f in files.items() if not f.with_suffix(".stats.json").exists()]
    if todo:
        lora = ("--adapter", adapter) if adapter else ()
        run(
            module, folder / "generate.log", "--model", model, *lora, "--max-seqs", 512,
            "--problems", *(sets[n] for n in todo), "--out", *(files[n] for n in todo), *extra,
        )  # fmt: skip
    for name, file in files.items():
        if not file.with_suffix(".summary.json").exists():
            run(
                "evaluate", folder / "evaluate.log", *(() if harness else ("--no-harness",)),
                "--problems", sets[name], "--samples", file,
            )  # fmt: skip
    return files


HEATS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


def best_temperature(
    run: Call, folder: Path, dev: Path, model: str, adapter: Path | None, n: int
) -> tuple[float, Path]:
    """The temperature with the best dev mean, and the scores file at that temperature."""
    sets = {f"dev_t{heat}": dev for heat in HEATS}
    files = sample(
        run, folder, sets, model, adapter, "--n", n, "--seed", 5, "--temperature", *HEATS
    )
    tables = {h: files[f"dev_t{h}"].with_suffix(".scores.jsonl") for h in HEATS}
    best = max(HEATS, key=lambda h: value_matrix(tables[h])[1].mean())
    return best, tables[best]


def merge(parts: list[Path], target: Path) -> int:
    rows = [line for part in parts for line in part.read_text(encoding="utf-8").splitlines()]
    target.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(rows)


def run_loop(args: argparse.Namespace, run: Call = call) -> Path:
    subject = domain.load(args.domain)
    root = RUNS / args.name
    root.mkdir(parents=True, exist_ok=True)
    config = root / "config.json"
    settings = {k: str(v) for k, v in vars(args).items() if k != "rounds"}
    if config.exists() and json.loads(config.read_text()) != settings:
        raise SystemExit(f"{config} was written with other settings; use a new --name")
    config.write_text(json.dumps(settings, indent=2))
    adapter: Path | None = args.start_adapter
    parts: list[Path] = [Path(p) for p in args.extra_data]
    for number in range(1, args.rounds + 1):
        folder = root / f"round{number}"
        source = None if args.frozen_generator else adapter
        # Evolution splits the same number of samples over its generations.
        search = ("--generations", args.generations) if args.generations > 1 else ()
        train = sample(
            run, folder, {"train": subject.train}, args.model, source,
            "--n", args.n // args.generations, *search, "--seed", 1000 * args.seed + number,
            "--temperature", args.temperature,
            "--skip", args.skip + (number - 1) * args.per_round, "--limit", args.per_round,
            module="evolve" if search else "generate", harness=False,
        )["train"]  # fmt: skip
        chosen = folder / "chosen.jsonl"
        if not chosen.exists():
            run(
                "select", folder / "select.log", "--problems", subject.train, "--samples", train,
                "--out", chosen, "--arm", args.arm, "--per-problem", args.per_problem,
                "--seed", args.seed,
            )  # fmt: skip
        parts.append(chosen)
        fresh = folder / "adapter"
        if not (fresh / "stats.json").exists():
            examples = merge([chosen] if args.chain else parts, folder / "sft.jsonl")
            start = ("--resume-adapter", adapter) if args.chain and adapter else ()
            run(
                "train_sft", folder / "train.log", "--data", folder / "sft.jsonl", "--out", fresh,
                "--model", args.model, "--seed", args.seed, "--epochs", args.epochs,
                "--lr", args.lr, "--batch", args.batch, "--accumulate", 16 // args.batch, *start,
            )  # fmt: skip
        else:
            examples = json.loads((fresh / "stats.json").read_text())["examples"]
        adapter = fresh
        sets = {"dev": subject.dev}
        if number == args.rounds:
            sets |= subject.regression
        if subject.known:
            sets["known"] = subject.known
        watched = sample(run, folder / "watch", sets, args.model, adapter, "--n", 4, "--seed", 0)
        done = root / f"round{number}.done"
        if not done.exists():
            scores = {}
            for name, file in {"train": train, **watched}.items():
                value = value_matrix(file.with_suffix(".scores.jsonl"))[1]
                scores[name] = [100 * value.mean(), 100 * value.max(axis=1).mean()]
            ledger.append(LEDGER, "round", run=args.name, number=number, examples=examples,
                          mean_and_best=scores)  # fmt: skip
            done.touch()
            line = {k: [round(float(x), 2) for x in v] for k, v in scores.items()}
            print(args.name, number, examples, json.dumps(line), flush=True)
    return adapter


def parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="code")
    parser.add_argument("--name", required=True)
    parser.add_argument("--arm", default="tests")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--per-round", type=int, default=600)
    parser.add_argument("--per-problem", type=int, default=4)
    parser.add_argument("--n", type=int, default=8)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--skip", type=int, default=0, help="training problems to leave unused")
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--batch", type=int, default=4, help="per step; 16 per update in total")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--generations", type=int, default=1, help="above 1: evolutionary search")
    parser.add_argument("--start-adapter", type=Path, help="samples round 1 instead of the base")
    parser.add_argument("--extra-data", nargs="*", default=[], help="more SFT files, every round")
    parser.add_argument("--chain", action="store_true", help="keep training the last adapter")
    parser.add_argument("--frozen-generator", action="store_true", help="always sample the base")
    return parser.parse_args()


if __name__ == "__main__":
    run_loop(parse())
