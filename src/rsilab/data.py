"""Converts public datasets to one JSONL format (see verify.Problem).

python -m rsilab.data humaneval|mbpp|lcb|codecontests|acecode [--shards N]
"""

import argparse
import ast
import base64
import json
import pickle
import zlib
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import hf_hub_download, list_repo_files

from rsilab.verify import Problem, compile_checker

DATA = Path.home() / "data"
LCB_AFTER = "2024-09-30"
MAX_TEST_BYTES = 200_000


def _parquet(repo: str, name: str):
    import pyarrow.parquet as pq

    return pq.ParquetFile(hf_hub_download(repo, name, repo_type="dataset"))


def humaneval() -> Iterator[Problem]:
    file = _parquet("evalplus/humanevalplus", "data/test-00000-of-00001-5973903632b82d40.parquet")
    for row in file.read().to_pylist():
        test = f"{row['test']}\ncheck({row['entry_point']})"
        yield Problem(
            row["task_id"], "humaneval+", "assert", row["prompt"], [{"code": test}], 15,
            fn=row["entry_point"], meta={"reference": row["prompt"] + row["canonical_solution"]},
        )  # fmt: skip


def mbpp() -> Iterator[Problem]:
    file = _parquet("evalplus/mbppplus", "data/test-00000-of-00001-d5781c9c51e02795.parquet")
    for row in file.read().to_pylist():
        prompt = f"{row['prompt']}\nYour code should pass this test:\n{row['test_list'][0]}"
        yield Problem(
            f"mbpp/{row['task_id']}",
            "mbpp+",
            "assert",
            prompt,
            [{"code": row["test"]}],
            15,
            meta={"reference": row["code"]},
        )


class _NoClasses(pickle.Unpickler):
    """LiveCodeBench ships pickled strings; refuse anything that could run code."""

    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def _lcb_tests(raw: str) -> list[dict]:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        import io

        packed = zlib.decompress(base64.b64decode(raw))
        return json.loads(_NoClasses(io.BytesIO(packed)).load())


def lcb() -> Iterator[Problem]:
    """Problems released after the model's data: the external anchor."""
    for name in ("test5.jsonl", "test6.jsonl"):
        path = hf_hub_download("livecodebench/code_generation_lite", name, repo_type="dataset")
        with open(path, encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                if row["contest_date"][:10] <= LCB_AFTER:
                    continue
                raw = json.loads(row["public_test_cases"]) + _lcb_tests(row["private_test_cases"])
                call = raw[0]["testtype"] == "functional"
                tests = [
                    {"args": [json.loads(x) for x in t["input"].split("\n")],
                     "output": json.loads(t["output"])}
                    if call else {"input": t["input"], "output": t["output"]}
                    for t in raw
                ]  # fmt: skip
                yield Problem(
                    f"lcb/{row['question_id']}", "lcb", "call" if call else "stdin",
                    row["question_content"], tests, 6,
                    fn=json.loads(row["metadata"]).get("func_name", ""),
                    starter=row["starter_code"],
                    meta={"date": row["contest_date"][:10], "difficulty": row["difficulty"],
                          "platform": row["platform"]},
                )  # fmt: skip


def codecontests(shards: int) -> Iterator[Problem]:
    """Trusted CodeContests+ problems whose checker also compiles here."""
    with ThreadPoolExecutor(8) as pool:
        problems = list(_trusted_codecontests(shards))
        works = pool.map(lambda p: not p.checker or compile_checker(p.checker), problems)
        kept = [p for p, ok in zip(problems, works, strict=True) if ok]
    print(f"dropped, checker does not compile: {len(problems) - len(kept)}", flush=True)
    yield from kept


def _trusted_codecontests(shards: int, minimum_rate: float = 0.9) -> Iterator[Problem]:
    """CodeContests+ 1x, only problems whose tests accept right and reject wrong code."""
    columns = ["id", "source", "title", "description", "time_limit", "checker", "test_cases",
               "true_positive_rate", "true_negative_rate"]  # fmt: skip
    dropped = Counter()
    for shard in range(shards):
        name = f"ccplus_1x/part-{shard:05d}-of-00020.parquet"
        for batch in _parquet("ByteDance-Seed/Code-Contests-Plus", name).iter_batches(
            8, columns=columns
        ):
            for row in batch.to_pylist():
                rates = (row["true_positive_rate"], row["true_negative_rate"])
                if None in rates or min(rates) < minimum_rate:
                    dropped["weak tests"] += 1
                    continue
                cases = row["test_cases"] or []
                small = [t for t in cases if len(t["input"]) + len(t["output"]) <= MAX_TEST_BYTES]
                # Dropping most tests would void the published error rates.
                if len(small) < 5 or len(small) < 0.8 * len(cases):
                    dropped["tests too large"] += 1
                    continue
                dropped["kept"] += 1
                seconds = min(10, max(4, 3 * (row["time_limit"] or 1000) // 1000))
                yield Problem(
                    f"cc/{row['source']}/{row['id']}", "codecontests+", "stdin",
                    f"{row['title']}\n\n{row['description']}", small, seconds,
                    checker=row["checker"] or "",
                    meta={"tpr": rates[0], "tnr": rates[1], "tests_total": len(cases)},
                )  # fmt: skip
        print(f"shard {shard}: {dict(dropped)}", flush=True)


def split_assert(line: str) -> tuple[str, str, str] | None:
    """`assert f(1, [2]) == 3` becomes ("f", "(1, [2])", "3"); None when it is not that simple."""
    try:
        node = ast.parse(line.strip()).body[0].test
        if not (isinstance(node, ast.Compare) and isinstance(node.ops[0], ast.Eq)):
            return None
        call, (want,) = node.left, node.comparators
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)) or call.keywords:
            return None
        args = tuple(ast.literal_eval(a) for a in call.args)
        return call.func.id, repr(args), repr(ast.literal_eval(want))
    except (SyntaxError, ValueError, AttributeError, IndexError, TypeError, RecursionError):
        return None


def acecode(limit: int) -> Iterator[Problem]:
    """Easier function-level problems with model-written tests that some solution fully passes."""
    dropped, kept = Counter(), 0
    for name in sorted(list_repo_files("TIGER-Lab/AceCode-87K", repo_type="dataset")):
        if not name.endswith(".parquet"):
            continue
        for batch in _parquet("TIGER-Lab/AceCode-87K", name).iter_batches(500):
            for row in batch.to_pylist():
                tests = [split_assert(t) for t in row["test_cases"]]
                rates = [i["pass_rate"] for i in row["inferences"]]
                if len(tests) < 5 or None in tests or len({t[0] for t in tests}) != 1:
                    dropped["tests not simple calls"] += 1
                elif len({t[2] for t in tests}) < 2:
                    dropped["one constant answer"] += 1
                elif max(rates, default=0) < 1:
                    dropped["never fully solved"] += 1
                else:
                    kept += 1
                    fn = tests[0][0]
                    yield Problem(
                        f"ace/{row['id']}", f"acecode/{row['source']}", "call",
                        f"{row['question']}\n\nName the function `{fn}`.",
                        [{"args": t[1], "output": t[2]} for t in tests], 4, fn=fn,
                    )  # fmt: skip
                    if kept == limit:
                        print(dict(dropped), flush=True)
                        return


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["humaneval", "mbpp", "lcb", "codecontests", "acecode"])
    parser.add_argument("--limit", type=int, default=3000)
    parser.add_argument("--shards", type=int, default=1)
    args = parser.parse_args()
    maker = {"humaneval": humaneval, "mbpp": mbpp, "lcb": lcb}.get(args.name)
    if maker:
        problems = maker()
    else:
        problems = acecode(args.limit) if args.name == "acecode" else codecontests(args.shards)
    DATA.mkdir(exist_ok=True)
    target, count = DATA / f"{args.name}.jsonl", 0
    with open(target, "w", encoding="utf-8") as f:
        for problem in problems:
            f.write(problem.to_json() + "\n")
            count += 1
    print(f"{target}: {count}")


if __name__ == "__main__":
    main()
