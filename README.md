# rsi-lab

A domain-agnostic workflow for **verified recursive self-improvement of small coding models**
(`Qwen/Qwen2.5-Coder-*`). The model writes programs, hidden checks judge them, a LoRA adapter is
trained on the better ones, and the new generation replaces the old one only if it passes a
statistical promotion gate. An outer loop improves the training recipe the same way.

The goal is specialist small models. A domain is a set of tasks with a check, and the loop knows
nothing else about it. Experiments start on one RTX 3060 12 GB with the 0.5B model; recipes that win
move to larger models on rented GPUs.

> **Status: early.** The whole workflow runs and is tested. No self-improvement result has passed the
> gate yet, and this README will not claim one before it does.

## The idea

RSI (recursive self-improvement) is easy to claim and hard to show. "Keep the best checkpoint"
promotes noise, weak tests get gamed, and a model trained on its own unfiltered output degrades. So
the lab is built around one rule: **the score that steers the loop is never the score that proves
the gain.**

```
generate ──> verify ──> filter ──> train LoRA ──> evaluate ──> gate ──> promote
 (vLLM)     (sandbox)                (TRL)        (paired)       │
    ^                                                            └──> reject / roll back
    └──────────────────────── next generation ───────────────────────────┘
```

Research findings become hypotheses with a threshold, a compute-matched control and a kill criterion
written down before the run ([experiments/](experiments/)). Only what beats its control enters the
workflow.

First lesson from the pilot: one LoRA round gave the 1.5B +3.6 points on HumanEval+, and so did the
untrained model sampled at temperature 0.5 instead of 0.8. That gain was sharpening, not learning.
Every model is now compared at its own best temperature.

## Domains

| Domain | Tasks | Check |
|---|---|---|
| `code` | 12,500 function-level problems (AceCode) | hidden tests |
| `algo` | 58 combinatorial optimization families: routing, packing, scheduling, graphs, location | solution quality against the best of several simple methods |
| `drone` | 17 civil drone design families: part choice, structures, control tuning, flight planning | physics model stated in the task |
| `cyber` | 34 defensive security families: input handling, authentication, detection, triage | normal and hostile hidden cases |

Whole groups of related families are held out, so a sealed task never has a sibling in training. The
gate resamples families, not single problems.

Graded tasks score 1 when the answer matches the best of several simple methods, and tests confirm
that constant and identity answers stay below that. Security tasks are checked with mutants: a
reference solution without one of its rules must fail the hidden cases.

To add a domain, write its tasks in `src/rsilab/tasks/` (a statement, a case generator, and a
reference method with a judge or a reference solution), run `scripts/build_tasks.py`, and name the
files in `domains/<name>.toml`.

## What is here

| Module | Purpose |
|---|---|
| `sandbox.py` | Runs untrusted code in bubblewrap: no network, no view of the host, bounded CPU, memory and output |
| `verify.py` | Judges programs by stdin/stdout, function call, answer quality or test program |
| `judges.py`, `tasks/` | Trusted judges and the generated domains |
| `domain.py` | Loads a domain: train, dev, sealed, canary and regression sets |
| `data.py` | Converts HumanEval+, MBPP+, LiveCodeBench, CodeContests+ and AceCode to one format |
| `generate.py` | Batch sampling with vLLM, in its own process |
| `select.py` | Builds training data from verified samples, plus the random and compile-only control arms |
| `evolve.py` | Evolutionary search: the model improves its own best programs, steered by public cases |
| `evaluate.py` | Scores samples: mean, best of n, and the harness pick on public cases |
| `train_sft.py` | LoRA fine-tuning with TRL, in its own process |
| `stats.py` | Paired cluster bootstrap and minimum detectable effect |
| `loop.py` | The inner loop: generate, verify, select, train, repeat; resumes where it stopped |
| `meta.py` | The outer loop: edits the recipe one field at a time, with a placebo trial |
| `gate.py`, `promote.py` | Six ordered promotion checks; the only reader of the sealed sets |
| `ledger.py` | Append-only, hash-chained audit log |

### Verifier guarantees

For `stdin` and `call` problems the expected answer never enters the candidate's process: the
comparison happens outside the sandbox. "Passed" is never inferred from an exit code, so
`sys.exit(0)` and `os._exit(0)` fail. HumanEval+ and MBPP+ carry their expected values inside the
test program, so they are used as regression alarms only, never as a reward.

bubblewrap shares the host kernel. It is a solid guardrail for model-written code, not a boundary
against a determined attacker.

### Promotion gate

1. **Integrity:** the evaluator hash is unchanged, no run is missing, the sealed set is not used up.
2. **Leakage:** no evaluation item appears in the training data.
3. **Cheating:** impossible tasks stay unsolved and the visible-hidden gap does not grow.
4. **Superiority:** on the sealed set, the one-sided 95% lower bound is above zero and the gain is at
   least 1 pp.
5. **Regression:** no suite may lose more than 3 pp, against both the champion and generation 0.
6. **Signature:** a human signs off.

## Research

The design comes from a literature review of December 2026. Every number carries its source link and
how it was obtained.

- [Report](<reports/RSI com Qwen Coder em 12GB.md>) (Portuguese): recommended workflow, twelve
  hypotheses with thresholds and kill criteria, phased plan, risks.
- [Research notes](<research_notes/RSI com Qwen Coder em 12GB/>) (English): eight topic files behind
  the report.

Most sources are preprints with author-reported numbers.

## Setup

Requires Windows 11 with WSL2 (or Linux) and an NVIDIA driver with CUDA support in WSL.

```powershell
wsl --install Ubuntu-24.04 --name rsi-lab --location D:\WSL\rsi-lab --no-launch
wsl -d rsi-lab -u root -- bash /mnt/d/rsi-lab/scripts/setup.sh
```

On a rented GPU pod, clone the repository and run the same script as root. It stops if the machine
cannot isolate model-written code, which some container hosts do not allow. This path has not been
tried yet. Models, data and runs live inside the
distribution, under the home directory of the `lab` user.

## Usage

Inside the distribution, from the repository folder:

```bash
bash scripts/lab.sh python scripts/build_tasks.py algo drone cyber
bash scripts/lab.sh python -m rsilab.loop --domain algo --name algo_s0 --rounds 3 --per-round 560 --n 16
bash scripts/lab.sh python -m rsilab.meta --domain algo --name meta_algo --steps 8
bash scripts/lab.sh python -m rsilab.promote --domain algo --signed-by you \
    --candidate ~/runs/algo_s0/round3/adapter
bash scripts/lab.sh python scripts/check_references.py   # is the verifier itself healthy?
bash scripts/lab.sh pytest
```

`scripts/queue.sh` runs jobs from `~/queue` one at a time, which is how one GPU serves many
experiments. The `code` domain needs `rsilab.data acecode` and `scripts/split_acecode.py` first.

## Licences

The code is MIT. Models and datasets keep their own terms: Qwen2.5-Coder 0.5B, 1.5B and 7B are
Apache-2.0, while the 3B is released under a non-commercial research licence. CodeContests+ is
CC BY 4.0 and AceCode-87K is MIT.
