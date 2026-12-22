"""Batch generation with vLLM. Runs as its own process so the GPU is free when it exits.

python -m rsilab.generate --problems p.jsonl --out samples.jsonl --model Qwen/... --n 8
Several --problems with as many --out share one model load. --temperature takes one value for all of
them or one per pair.
"""

import argparse
import itertools
import json
import time
from pathlib import Path

INSTRUCTION = {
    "stdin": (
        "Write a Python program that solves the problem below. Read from standard input and "
        "write to standard output. Answer with one ```python code block.\n\n"
    ),
    "call": (
        "Solve the problem below in Python. Complete the given starter code, keeping its names. "
        "Answer with one ```python code block.\n\n"
    ),
    "score": (
        "Write a Python function for the optimization task below. It is graded by the quality of "
        "its answers on hidden cases, so aim for the best objective you can. Each case allows 0.6 "
        "seconds. Use only the Python standard library. "
        "Answer with one ```python code block.\n\n"
    ),
    "assert": "Complete the task below in Python. Answer with one ```python code block.\n\n",
}


def user_message(problem: dict) -> str:
    text = INSTRUCTION[problem["kind"]] + problem["prompt"].strip()
    if problem["starter"]:
        text += f"\n\nStarter code:\n```python\n{problem['starter'].strip()}\n```"
    return text


def _without_tests(line: str) -> dict:
    """Hidden tests stay out of the generating process (and out of its memory)."""
    row = json.loads(line)
    return {key: row[key] for key in ("id", "kind", "prompt", "starter")}


def _end(args) -> int | None:
    return None if args.limit is None else args.skip + args.limit


def load_engine(args):
    from vllm import LLM

    return LLM(
        args.model,
        max_model_len=args.max_prompt + args.max_tokens,
        gpu_memory_utilization=args.gpu_memory,
        max_num_seqs=args.max_seqs,
        enable_lora=bool(args.adapter),
        max_lora_rank=64,
        seed=args.seed,
    )


def request(adapter: str | None):
    from vllm.lora.request import LoRARequest

    return LoRARequest("candidate", 1, adapter) if adapter else None


def prompt_ids(tokenizer, message: str) -> list[int]:
    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": message}], tokenize=False, add_generation_prompt=True
    )
    return tokenizer(text, add_special_tokens=False)["input_ids"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problems", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, nargs="+", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", help="LoRA adapter folder")
    parser.add_argument("--n", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--max-prompt", type=int, default=2048)
    parser.add_argument("--temperature", type=float, nargs="+", default=[0.8])
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--gpu-memory", type=float, default=0.80)
    parser.add_argument("--max-seqs", type=int, default=128)
    parser.add_argument("--skip", type=int, default=0)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    if len(args.problems) != len(args.out):
        parser.error("give one --out per --problems")
    if len(args.temperature) == 1:
        args.temperature *= len(args.out)

    start = time.monotonic()
    llm = load_engine(args)
    load_seconds = time.monotonic() - start
    for source, target, heat in zip(args.problems, args.out, args.temperature, strict=True):
        _generate(llm, source, target, heat, load_seconds, args)


def _generate(llm, source: Path, target: Path, heat: float, load_seconds: float, args) -> None:
    from vllm import SamplingParams

    with open(source, encoding="utf-8") as f:
        problems = [_without_tests(line) for line in itertools.islice(f, args.skip, _end(args))]
    tokenizer = llm.get_tokenizer()
    prompts, kept = [], []
    for problem in problems:
        ids = prompt_ids(tokenizer, user_message(problem))
        prompts.append({"prompt_token_ids": ids})
        kept.append(len(ids) <= args.max_prompt)
    sampling = SamplingParams(
        n=args.n if heat > 0 else 1,  # greedy answers are all the same; repeated below
        temperature=heat,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
        seed=args.seed,
    )
    start = time.monotonic()
    fitting = [p for p, keep in zip(prompts, kept, strict=True) if keep]
    outputs = iter(llm.generate(fitting, sampling, lora_request=request(args.adapter)))
    seconds = time.monotonic() - start

    tokens = truncated = 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        for problem, keep in zip(problems, kept, strict=True):
            # A prompt that does not fit still counts: it scores zero instead of vanishing.
            completions = next(outputs).outputs if keep else []
            tokens += sum(len(c.token_ids) for c in completions)
            truncated += sum(c.finish_reason == "length" for c in completions)
            texts = [c.text for c in completions] or [""]
            if len(texts) == 1:
                texts *= args.n
            f.write(json.dumps({"id": problem["id"], "texts": texts}, ensure_ascii=False) + "\n")
    stats = {
        "args": {k: str(v) for k, v in vars(args).items()},
        "temperature": heat,
        "problems": len(problems),
        "prompts_too_long": kept.count(False),
        "output_tokens": tokens,
        "truncated": truncated,
        "load_seconds": round(load_seconds, 1),
        "generate_seconds": round(seconds, 1),
        "tokens_per_second": round(tokens / seconds, 1),
    }
    target.with_suffix(".stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
