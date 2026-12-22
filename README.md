# rsi-lab

A one-GPU lab for **verified self-improvement of small coding models**
(`Qwen/Qwen2.5-Coder-*`). The model writes solutions, hidden tests judge them, a LoRA adapter is
trained on the accepted ones, and the new generation replaces the old one only if it passes a
statistical promotion gate.

It runs on a single RTX 3060 12 GB first and is meant to move to cloud GPUs later.

> **Status: early.** The verifier, statistics, gate and audit log work and are tested. No
> self-improvement result has been obtained yet, and this README will not claim one before the gate
> does.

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
written down before the run. Only what beats its control enters the workflow.

## What is here

| Module | Purpose |
|---|---|
| `sandbox.py` | Runs untrusted code in bubblewrap: no network, no view of the host, bounded CPU, memory and output |
| `verify.py` | Judges solutions by stdin/stdout, function call or test program, with testlib checkers |
| `data.py` | Converts HumanEval+, MBPP+, LiveCodeBench, CodeContests+ and AceCode to one format |
| `generate.py` | Batch sampling with vLLM, in its own process |
| `select.py` | Builds training data from verified samples, plus the random and compile-only control arms |
| `evaluate.py` | Scores samples and reports pass@1 and pass@n |
| `train_sft.py` | LoRA fine-tuning with TRL, in its own process |
| `stats.py` | Paired cluster bootstrap and minimum detectable effect |
| `gate.py` | Six ordered promotion checks that return one bit to the loop |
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
wsl -d rsi-lab -u root -- bash /mnt/d/rsi-lab/scripts/setup_wsl.sh
```

The setup script expects the repository at `D:\rsi-lab`. Models, data and runs live inside the
distribution, under the home directory of the `lab` user.

## Usage

Inside the distribution, from the repository folder:

```bash
bash scripts/lab.sh python -m rsilab.data humaneval
bash scripts/lab.sh python -m rsilab.generate --problems ~/data/humaneval.jsonl \
    --out ~/runs/base/humaneval.jsonl --model Qwen/Qwen2.5-Coder-1.5B-Instruct --n 8
bash scripts/lab.sh python -m rsilab.evaluate --problems ~/data/humaneval.jsonl \
    --samples ~/runs/base/humaneval.jsonl
bash scripts/lab.sh python scripts/check_references.py   # is the verifier itself healthy?
bash scripts/lab.sh pytest
```

## Licences

The code is MIT. Models and datasets keep their own terms: Qwen2.5-Coder 0.5B, 1.5B and 7B are
Apache-2.0, while the 3B is released under a non-commercial research licence. CodeContests+ is
CC BY 4.0 and AceCode-87K is MIT.
