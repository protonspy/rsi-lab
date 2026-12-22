"""Asks the gate whether a candidate may replace the champion of a domain.

python -m rsilab.promote --domain code --candidate ~/runs/x/round3/adapter [--base-adapter ...]

Training sharpens a model much as a lower temperature does, so every model first picks its best
temperature on dev. Without that step a worthless adapter looks like a gain of several points.

This is the only module that reads a sealed set. It logs every query, prints one bit, and leaves the
details in the audit log.
"""

import argparse
import json
from pathlib import Path

from rsilab import domain, ledger
from rsilab.evaluate import value_matrix
from rsilab.gate import Evidence, decide
from rsilab.loop import LEDGER, MODEL, RUNS, call, sample
from rsilab.select import leaked

EVALUATOR = [
    Path(__file__).with_name(f"{n}.py") for n in ("verify", "sandbox", "judges", "evaluate")
]


HEATS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


def best_temperature(folder: Path, dev: Path, model: str, adapter: Path | None, n: int) -> float:
    sets = {f"dev_t{heat}": dev for heat in HEATS}
    sample(call, folder, sets, model, adapter, "--n", n, "--seed", 5, "--temperature", *HEATS)
    means = {h: scores(folder, f"dev_t{h}")[1].mean() for h in HEATS}
    return max(HEATS, key=means.get)


def evaluate_model(subject: domain.Domain, model: str, adapter: Path | None, n: int) -> Path:
    """Scores one model on the domain's final sets, once; returns the folder."""
    label = "base" if adapter is None else "_".join(adapter.parts[-3:])
    folder = RUNS / "sealed" / subject.name / f"{model.split('/')[-1]}_{label}"
    heat = best_temperature(folder, subject.dev, model, adapter, n)
    sets = {"sealed": subject.sealed, "canary": subject.canary, **subject.regression}
    sample(call, folder, sets, model, adapter, "--n", n, "--seed", 77, "--temperature", heat)
    return folder


def scores(folder: Path, name: str):
    return value_matrix(folder / f"{name}.scores.jsonl")


def families(problems: Path, ids: list[str]) -> list[str]:
    """Variants of one family rise and fall together, so the bootstrap resamples families."""
    with open(problems, encoding="utf-8") as f:
        family = {row["id"]: row.get("family") for row in map(json.loads, f)}
    return [family[i] or i for i in ids]


def training_leaks(subject: domain.Domain, adapter: Path) -> int:
    with open(adapter.parent / "sft.jsonl", encoding="utf-8") as f:
        used = {row["id"]: row["prompt"] for row in map(json.loads, f)}
    held = []
    for path in (subject.sealed, *subject.regression.values()):
        with open(path, encoding="utf-8") as f:
            held += [json.loads(line)["prompt"] for line in f]
    return len(leaked(used, held))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="code")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--base-adapter", type=Path, help="the champion; default: untrained model")
    parser.add_argument("--n", type=int, default=4)
    parser.add_argument("--signed-by", default="")
    args = parser.parse_args()
    subject = domain.load(args.domain)

    events = ledger.read(LEDGER)
    # The evaluator that scored generation 0 is the reference for the whole domain.
    evaluator = ledger.tree_hash([*EVALUATOR, subject.sealed])
    first = next((e for e in events if e["kind"] == "gate" and e["domain"] == subject.name), None)
    queries = sum(e["kind"] == "gate" and e["domain"] == subject.name for e in events)

    origin = evaluate_model(subject, args.model, None, args.n)
    champion = (
        evaluate_model(subject, args.model, args.base_adapter, args.n)
        if args.base_adapter
        else origin
    )
    candidate = evaluate_model(subject, args.model, args.candidate, args.n)
    ids, base = scores(champion, "sealed")
    new_ids, new = scores(candidate, "sealed")
    regressions = {}
    for name in subject.regression:
        after = scores(candidate, name)[1]
        regressions[f"{name} vs champion"] = (scores(champion, name)[1], after)
        regressions[f"{name} vs generation 0"] = (scores(origin, name)[1], after)
    evidence = Evidence(
        evaluator_hash=evaluator,
        expected_evaluator_hash=first["evaluator"] if first else evaluator,
        missing_runs=len(set(ids) ^ set(new_ids)),
        leaked_items=training_leaks(subject, args.candidate),
        canaries_passed=int((scores(candidate, "canary")[1] > 0).sum()),
        gap_growth_pp=0.0,  # hidden tests are never shown, so there is no visible score to compare
        sealed_queries_used=queries,
        sealed_base=base,
        sealed_candidate=new,
        sealed_clusters=families(subject.sealed, ids),
        regressions=regressions,
        signed_by=args.signed_by,
    )
    decision = decide(evidence)
    ledger.append(
        LEDGER, "gate", domain=subject.name, candidate=str(args.candidate),
        champion=str(args.base_adapter), evaluator=evaluator, promote=decision.promote,
        failed=decision.failed, detail=decision.detail, signed_by=args.signed_by,
    )  # fmt: skip
    print("promote" if decision.promote else "reject")


if __name__ == "__main__":
    main()
