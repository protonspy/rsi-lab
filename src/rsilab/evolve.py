"""Evolutionary search: the model improves its own best programs, steered by public cases.

python -m rsilab.evolve --problems p.jsonl --out s.jsonl --model Qwen/... --generations 4 --n 8

Writes the same samples file as rsilab.generate, all generations together, so the fair control is
plain sampling with n x generations samples. Hidden tests never enter this process.
"""

import argparse
import itertools
import json
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

from rsilab.generate import load_engine, prompt_ids, request, user_message
from rsilab.verify import Problem, extract_code, verify_many

ISLANDS = 2
"""Half of the parents come from the best programs, half from a random draw of valid ones."""


@dataclass
class Search:
    problem: Problem
    texts: list[str] = field(default_factory=list)
    tried: list[tuple[float, str, str]] = field(default_factory=list)
    """(public value, code, reason) of every program so far."""

    def message(self, rng: random.Random) -> str:
        """The plain task, or the task with a parent program to beat."""
        task = user_message(vars(self.problem))
        parent = self.parent(rng)
        if parent is None:
            return task
        value, code, _ = parent
        if self.problem.kind == "score":
            verdict = f"It scores {value:.3f} on sample cases; a simple greedy method scores 1.000."
        else:
            verdict = "It passes the sample cases." if value else "It fails a sample case."
        return (
            f"{task}\n\nHere is an earlier program for this task. {verdict}\n"
            f"```python\n{code}\n```\n"
            "Write a better program. You may use a different algorithm."
        )

    def parent(self, rng: random.Random) -> tuple[float, str, str] | None:
        """No parent until something works: broken programs mislead a small model."""
        valid = {code: (value, code, why) for value, code, why in self.tried if value > 0}
        if not valid:
            return None
        ranked = sorted(valid.values(), key=lambda t: -t[0])
        pool = ranked[:3] if rng.randrange(ISLANDS) == 0 else ranked
        return rng.choice(pool)


def read(path: Path, skip: int, limit: int | None) -> list[Problem]:
    with open(path, encoding="utf-8") as f:
        rows = [
            json.loads(line)
            for line in itertools.islice(f, skip, None if limit is None else skip + limit)
        ]
    if not all(row["public"] for row in rows):
        raise SystemExit(f"{path}: evolution needs public cases for every problem")
    return [Problem(**{**row, "tests": row["public"], "public": []}) for row in rows]


def step(searches: list[Search], ask, n: int, rng: random.Random) -> None:
    """One generation: n programs per problem, each from its own parent."""
    owners = [s for s in searches for _ in range(n)]
    answers = ask([s.message(rng) for s in owners])
    codes = [extract_code(a) for a in answers]
    verdicts = verify_many([(s.problem, c) for s, c in zip(owners, codes, strict=True)])
    for search, answer, code, verdict in zip(owners, answers, codes, verdicts, strict=True):
        search.texts.append(answer)
        search.tried.append((verdict.value, code, verdict.reason))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problems", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, nargs="+", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter")
    parser.add_argument("--generations", type=int, default=4)
    parser.add_argument("--n", type=int, default=8, help="programs per problem and generation")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--max-prompt", type=int, default=3072)
    parser.add_argument("--max-seqs", type=int, default=512)
    parser.add_argument("--gpu-memory", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--skip", type=int, default=0)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    from vllm import SamplingParams

    llm = load_engine(args)
    tokenizer = llm.get_tokenizer()
    calls = itertools.count(1000 * args.seed)

    def ask(messages: list[str]) -> list[str]:
        ids = [prompt_ids(tokenizer, m) for m in messages]
        fits = [len(x) <= args.max_prompt for x in ids]
        sampling = [
            SamplingParams(
                temperature=args.temperature, top_p=0.95, max_tokens=args.max_tokens,
                seed=next(calls),
            )
            for ok in fits if ok
        ]  # fmt: skip
        inputs = [{"prompt_token_ids": x} for x, ok in zip(ids, fits, strict=True) if ok]
        done = iter(llm.generate(inputs, sampling, lora_request=request(args.adapter)))
        return [next(done).outputs[0].text if ok else "" for ok in fits]

    for source, target in zip(args.problems, args.out, strict=True):
        start, rng = time.monotonic(), random.Random(args.seed)
        searches = [Search(p) for p in read(source, args.skip, args.limit)]
        trace = []
        for _ in range(args.generations):
            step(searches, ask, args.n, rng)
            best = [max(v for v, _, _ in s.tried) for s in searches]
            trace.append(round(100 * sum(best) / len(best), 2))
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            for s in searches:
                row = {"id": s.problem.id, "texts": s.texts}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        stats = {
            "args": {k: str(v) for k, v in vars(args).items()},
            "best_public_value_by_generation": trace,
            "seconds": round(time.monotonic() - start, 1),
        }
        target.with_suffix(".stats.json").write_text(json.dumps(stats, indent=2))
        print(json.dumps(stats))


if __name__ == "__main__":
    main()
