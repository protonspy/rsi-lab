# Weight self-improvement of small language models from self-generated, automatically verified data

Reading conventions used in every section:

- **pass@1** = one attempt per problem (greedy or single sample). **avg@32 / mean@16** = mean correctness of many independent samples, comparable in meaning to pass@1 but less noisy. **best-of-N / pass@k** = several attempts per problem, always labelled; never compare it with pass@1.
- HE = HumanEval, HE+ = HumanEval+, MBPP+ = MBPP+, LCB = LiveCodeBench, BCB = BigCodeBench.
- "Teacher-free" means no stronger model supplies solutions, labels or tests. "Label-free" means no reference solutions or human tests are used.
- Numbers were read from the paper full text (arXiv HTML) unless marked "abstract only", "snippet only" or "model card".
- Arithmetic done by the researcher is marked "computed".

## 1. Expert iteration and rejection-sampling families: gain per iteration, rounds until plateau, model sizes

### Takeaway

Most of the gain arrives in round 1, rounds 2 and 3 add little, and the published record shows no compounding. Loops that kept improving for four rounds (rStar-Math) used ground-truth answers, tree search and a teacher-bootstrapped first round, not plain resampling.

### Cited Findings

**Pooled evidence (best single source for expected effect size)**

- A December 2026 meta-analysis of 720 series from 55 studies (0.5B to 70B) finds a pooled change of +6.2 accuracy points (95% CI 4.6 to 7.9), a median series of +3.8 points (IQR 1.2 to 9.6), and 13% of series ending below their start. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- By loop type, the log-odds change is 0.18 [0.10, 0.26] for a single round, 0.35 [0.24, 0.45] for multi-round discrete loops, and 0.63 [0.37, 0.89] for online RL. The prediction intervals shown for discrete loops include losses (for example −0.35 to 1.04 for multi-round). [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- On the 31 series that report rounds 1 to 3, cumulative log-odds are 0.23, 0.30 and 0.33. The increments after round 1 are 0.07 (p=0.072) and 0.03 (p=0.315). The author states there is no evidence of acceleration and that the data cannot separate a plateau from slow continued growth. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- Counterpoint in the same paper: in 72% of series the best round is the last one reported, so most loops had not visibly degraded when authors stopped. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- No detectable model-size slope (0.01 per log-parameter, CI −0.06 to 0.08). [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- Study quality is weak: only 3 of 55 studies ran at least three seeds, 9 had a baseline with the same sampling and training budget, and 15 selected checkpoints or hyperparameters on the test benchmark. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- Caveat: single-author preprint, and the data extraction was done by language-model instances; the author lists a human audit as future work. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)

**Evidence table: iterated or one-round self-training**

| Method | Model | Benchmark and metric | Before → after (per round where given) | Data | Source |
|---|---|---|---|---|---|
| RFT, 1 round, k=100 samples | LLaMA-7B | GSM8K, single answer | SFT 35.9 → 41.7 | GSM8K train | [2308.01825](https://arxiv.org/abs/2308.01825) |
| RFT, 1 round | LLaMA2-7B / 13B | GSM8K, single answer | 41.6 → 47.5 / 50.0 → 54.8 | same | [2308.01825](https://arxiv.org/abs/2308.01825) |
| RFT, 1 round | LLaMA-33B | GSM8K, single answer | 54.6 → 54.5 (no gain) | same | [2308.01825](https://arxiv.org/abs/2308.01825) |
| ReST-EM vs online RFT vs B-STaR | Mistral-7B | GSM8K pass@1 | SFT 36.6 → 46.3 / 46.8 / 53.8 | multi-round | [2412.17256](https://arxiv.org/abs/2412.17256) |
| same | Mistral-7B | MATH pass@1 | SFT 17.0 → 24.2 / 23.2 / 27.8 | multi-round | [2412.17256](https://arxiv.org/abs/2412.17256) |
| same | Llama-3-8B | APPS (code) pass@1 | SFT 9.3 → 14.5 / 17.3 / 19.6 | multi-round | [2412.17256](https://arxiv.org/abs/2412.17256) |
| rStar-Math policy only, 4 rounds | Qwen2.5-Math-7B | MATH-500, no search | 58.8 → 69.6 → 73.6 → 75.8 → 78.4 | 747k problems with ground-truth answers | [2501.04519](https://arxiv.org/abs/2501.04519) |
| same | same | AIME 2024, no search | 0 → 3.3 → 10.0 → 16.7 → 26.7 | same | [2501.04519](https://arxiv.org/abs/2501.04519) |
| same | same | GSM8K, no search | 91.6 → 88.4 → 89.1 → 89.3 → 89.7 (stays below start) | same | [2501.04519](https://arxiv.org/abs/2501.04519) |
| Sol-Ver (solver + verifier, SFT+DPO), 3 rounds | Llama-3.1-8B | LCB pass@1 | 18.23 → 25.97 → 26.38 → 27.24 | self-generated | [2502.14948](https://arxiv.org/abs/2502.14948) |
| same | same | MBPP pass@1 | 38.60 → 40.80 → 40.80 → 41.00 | same | [2502.14948](https://arxiv.org/abs/2502.14948) |
| UCoder, label-free consensus, 6 rounds | Qwen2.5-Coder-7B (base) | HE+ pass@1 | 67.1 → 74.4 → 77.4 → 76.8 → 77.4 → 75.0 → 76.8 | self-generated, 128 candidates per problem | [2512.17385](https://arxiv.org/abs/2512.17385) |
| same | same | MBPP+ pass@1 | 63.0 → 63.0 → 66.4 → 69.0 → 66.4 → 71.2 → 72.2 | same | [2512.17385](https://arxiv.org/abs/2512.17385) |
| same | same | LCB pass@1 | 13.0 → 15.3 → 14.5 → 21.4 → 14.5 → 20.6 → 22.9 | same | [2512.17385](https://arxiv.org/abs/2512.17385) |

**Notes on individual methods**

- Sol-Ver: about 86% of its total LCB gain came in round 1 (computed: 7.74 of 9.01 points). Its false-positive test rate on LCB fell only from 20.76% to 18.63%. [Sol-Ver](https://arxiv.org/abs/2502.14948)
- ReST-EM on code (APPS): most of the gain comes from the first iteration; further iterations regress on APPS and HumanEval, which the authors attribute to overfitting a small problem set. Training accuracy keeps rising while test accuracy does not. [ReST-EM](https://arxiv.org/abs/2312.06585)
- ReST-EM mitigation: fine-tuning from the original base checkpoint every round, instead of from the previous round's checkpoint, gives comparable task performance and much better transfer. [ReST-EM](https://arxiv.org/abs/2312.06585)
- B-STaR reports that earlier work shows "quick saturation after merely 3-5 self-improvement iterations", with a sharp drop in response diversity. Its remedy adjusts sampling temperature (0.5 to 1.1) and the reward threshold during training. [B-STaR](https://arxiv.org/abs/2412.17256)
- "Self-improvement reversal": pass@1 rises across iterations while output diversity and out-of-distribution generalization fall. [Progress or Regress](https://arxiv.org/abs/2407.05013)
- V-STaR trains a verifier from both correct and incorrect samples, with LLaMA2/CodeLLaMA 7B and 13B, LoRA, 3 iterations and 16 samples per problem; it reports pass@1 and best-of-64 separately, but only in figures. [V-STaR](https://arxiv.org/abs/2402.06457)
- rStar-Math round 1 was bootstrapped by an external model (DeepSeek-Coder-V2-Instruct), and each later round used 16 MCTS rollouts per problem. With search and a process reward model at inference it reaches 90.0 (7B) and 88.6 (1.5B) on MATH; these are search results, not pass@1. [rStar-Math](https://arxiv.org/abs/2501.04519)
- rStar-Math coverage of the training problems grew 60.17% → 66.60% → 77.86% → 90.25% over rounds, and 19 of 20 sampled still-unsolved problems had wrong labels. [rStar-Math](https://arxiv.org/abs/2501.04519)
- UCoder: best iteration was 6 for 7B, 5 for 14B and 4 for 32B, then scores oscillate. The 7B iteration-2 and iteration-4 rows are identical across the visible columns, which suggests a table error. [UCoder](https://arxiv.org/abs/2512.17385)
- UCoder's final 7B is below the official instruct model on HE+ (76.8 vs 84.1), about level on MBPP+ (72.2 vs 71.7) and above it on LCB (22.9 vs 18.2). [UCoder](https://arxiv.org/abs/2512.17385)
- rStar-Coder is often listed with this family but is one-shot SFT on teacher data (QwQ-32B solutions, GPT-4o test inputs; 418K problems, 580K solutions). Gains over base: Qwen2.5-Coder-1.5B LCB pass@1 +33.6 to 40.1 and HE+ +16.5 to 81.7; Qwen2.5-Coder-7B LCB 17.4 → 57.3 and HE+ 84.1 → 90.8. It measures the size of the teacher effect, not self-improvement. [rStar-Coder](https://arxiv.org/abs/2505.21297)
- For data generation, blind resampling matched or beat self-repair with feedback at 1.5B, 3B and 7B on MBPP+ while using 2.5 to 5.5 times fewer tokens; conditioning on a failed attempt cost 6.1 points at 1.5B (p=0.006). [2607.26117](https://arxiv.org/abs/2607.26117)

### Inferences

- (Inference) Plan for 2 to 3 rounds per domain, with a held-out stop rule. A fourth round needs new problems, a better verifier or search, not just more resampling.
- (Inference) An experiment on a small model should expect single-digit gains. A design with one seed on HumanEval (164 problems) cannot resolve a +3 to +4 point effect.
- (Inference) Restarting each round from the base checkpoint with accumulated data is cheap to test and has direct support from ReST-EM.

### Gaps

- ReST-EM and V-STaR per-round values appear only in figures; no exact numbers were extracted.
- No published loop was found that runs four or more rounds, gated by functional unit tests, on Qwen2.5-Coder at 3B or below.

## 2. RL with verifiable rewards on Qwen2.5 / Qwen2.5-Coder at 7B or below: gains, data, steps, hardware, smallest robust size

### Takeaway

Verifiable-reward RL works on Qwen2.5-Coder at 1.5B and 3B, typically +4 to +5 points on general code and +12 to +17 points on narrow domains such as text-to-SQL. Plain pass/fail GRPO can also give zero average gain at 1.5B. At 0.5B gains are credible only in narrow domains with partial-credit rewards.

### Cited Findings

**Baselines (compare against Instruct, not Base)**

- Qwen2.5-Coder base models score HE / HE+ / MBPP: 0.5B 28.0 / 23.8 / 52.9; 1.5B 43.9 / 36.6 / 69.2; 3B 52.4 / 42.7 / 72.2; 7B 61.6 / 53.0 / 76.9. The 7B-Instruct scores 88.4 / 84.1 / 83.5. [Qwen2.5-Coder report](https://arxiv.org/abs/2409.12186)

**Evidence table: general code**

| Method and data | Model | Metric | Before → after | Steps / hardware | Source |
|---|---|---|---|---|---|
| GRPO, golden tests, 9,688 KodCode questions | Qwen2.5-Coder-1.5B-Instruct | avg@32: HE+ / MBPP+ / BCB / mean | 63.42 / 60.87 / 29.34 / 51.21 → 71.15 / 63.30 / 34.23 / 56.23 | 111 steps, 8 rollouts, config of 8 GPUs per node | [Code-A1](https://arxiv.org/abs/2603.15611) |
| same | 3B-Instruct | same | 77.63 / 63.12 / 41.78 / 60.84 → 81.96 / 68.05 / 45.41 / 65.14 | same | [Code-A1](https://arxiv.org/abs/2603.15611) |
| same | 7B-Instruct | same | 83.69 / 71.95 / 49.41 / 68.35 → 84.68 / 74.16 / 52.28 / 70.37 | same family | [Code-A1](https://arxiv.org/abs/2603.15611) |
| Plain GRPO, 27K problems | Qwen2.5-Coder-1.5B | HE / LeetCode / LCB / average | 70.1 / 17.8 / 12.5 / 33.5 → 65.2 / 17.8 / 17.4 / 33.5 (**zero average gain**) | about 3 days per run | [CodeRL+](https://arxiv.org/abs/2510.18471) |
| CodeRL+ (adds prediction of execution state) | Qwen2.5-Coder-1.5B | same | → 75.0 / 37.8 / 17.4 / 43.4 | same | [CodeRL+](https://arxiv.org/abs/2510.18471) |
| Plain GRPO, then CodeRL+ | Qwen2.5-Coder-7B-Instruct | same | 88.4 / 50.6 / 34.3 / 57.8 → 87.2 / 60.0 / 35.4 / 60.9 → 90.9 / 63.3 / 36.9 / 63.7 | same | [CodeRL+](https://arxiv.org/abs/2510.18471) |
| AceCoder, synthetic tests filtered by a 32B model | Qwen2.5-Coder-7B-Instruct | greedy pass@1, average | 55.2 → 55.9 (HE+ 86.0 → 84.8) | not extracted | [AceCoder](https://arxiv.org/abs/2502.01718) |
| same | Qwen2.5-Coder-7B **Base** | greedy pass@1, average | 44.4 → 52.3 (HE+ 53.0 → 78.0; LCB 28.7 → 28.5) | same | [AceCoder](https://arxiv.org/abs/2502.01718) |
| Offline RL (RLOO + GRPO advantage) | Qwen2.5-Coder-0.5B | MBPP pass@1 | 36.2 → 39.4 (SFT 35.0) | **one A100 80GB, under 5 h** | [2605.28409](https://arxiv.org/abs/2605.28409) |
| same | Qwen2.5-Coder-7B | MBPP pass@1 | 64.4 → 64.0 (no gain) | one A100 80GB, under 30 h | [2605.28409](https://arxiv.org/abs/2605.28409) |
| same, APPS+ intro / interview / competition | Qwen2.5-Coder-7B | pass@1 | 4.5 / 7.01 / 1.42 → 7.72 / 12.14 / 2.67 | same | [2605.28409](https://arxiv.org/abs/2605.28409) |
| GRPO / DAPO / MicroCoder-GRPO | Qwen3-1.7B | LCB v6 | 16.1 → 19.3 / 20.4 / 23.3 | about 300 steps | [2603.07777](https://arxiv.org/abs/2603.07777) |

**Evidence table: narrow domains (most relevant to a specialist)**

| Domain and method | Model | Metric | Before → after | Data / hardware | Source |
|---|---|---|---|---|---|
| Text-to-SQL, RL only, execution reward with partial credit, no teacher | Qwen2.5-Coder-0.5B | BIRD-dev execution accuracy | 0.089 → 0.254 | 9,007 BIRD samples, 567 steps | [Think2SQL](https://arxiv.org/abs/2504.15077) |
| same | 1.5B | same | 0.275 → 0.442 | same | [Think2SQL](https://arxiv.org/abs/2504.15077) |
| same | 3B | same | 0.382 → 0.500 | same; 40 h on 8×H100 | [Think2SQL](https://arxiv.org/abs/2504.15077) |
| same | 7B | same | 0.476 → 0.561 | same; 60 h on 8×H100 | [Think2SQL](https://arxiv.org/abs/2504.15077) |
| Security + function, PPO with static analyzer and unit tests | Qwen2.5-Coder-0.5B / 3B / 7B-Instruct | SecCodePLT+, joint score | 0.037 → 0.396 / 0.110 → 0.604 / 0.110 → 0.616 | 655 training tasks; 8×H100 | [ReaL](https://arxiv.org/abs/2505.22704) |
| SQL-injection-safe code | same | SafeSQL, joint score | 0.20 → 0.694 / 0.271 → 0.847 / 0.588 → 0.859 | 339 training tasks | [ReaL](https://arxiv.org/abs/2505.22704) |
| Maintainability + function | same | APPS+ quality, joint score | 0.050 → 0.291 / 0.098 → 0.524 / 0.108 → 0.620 | 2,038 training tasks | [ReaL](https://arxiv.org/abs/2505.22704) |
| Vulnerability detection, 5 languages, 32B teacher feedback | Qwen2.5-Coder-Instruct 0.5B / 1.5B / 7B | average F1, classifier baseline → method | 71.49 → 78.35 / 72.17 → 81.03 / 75.58 → 81.47 | 18,000 preference samples | [R2Vul](https://arxiv.org/abs/2504.04699) |
| Verilog, teacher distillation then RL | Qwen2.5-Coder-7B-Instruct | VerilogEval v2 pass@1 | 31.3 → 65.2 (distill) → 68.8 (RL) | about 2,656 A100-hours; RL set 3.1K | [CodeV-R1](https://arxiv.org/abs/2505.24183) |
| same | same | RTLLM v1.1 pass@1 | 32.2 → 57.4 → 72.9 | same | [CodeV-R1](https://arxiv.org/abs/2505.24183) |

**Reward design and supporting facts**

- Think2SQL: partial-credit reward beat exact-match reward (3B 0.500 vs 0.485; 7B 0.561 vs 0.552), and RL alone beat SFT followed by RL (3B 0.482). The models are Qwen2.5-Coder-Instruct, with one fixed training seed. [Think2SQL](https://arxiv.org/abs/2504.15077)
- ReaL: single-objective rewards are gamed. At 0.5B, a quality-only reward dropped function to 0.073, and a function-only reward dropped quality from 0.360 to 0.140. On SecCodePLT+ at 0.5B, plain SFT (0.457) beat RL (0.396). [ReaL](https://arxiv.org/abs/2505.22704)
- SecCoderX trains Qwen2.5-Coder-3B and 7B with a vulnerability reward model and reports roughly +10% Effective Safety Rate over the unaligned model, where earlier methods lost 14% to 54%. [SecCoderX](https://arxiv.org/abs/2602.07422)
- Scaling study over 63 Qwen2.5 math models, each configuration repeated three times: 0.5B learns but is the least data- and compute-efficient; total data volume matters more than uniqueness when data is limited. [2509.25300](https://arxiv.org/abs/2509.25300)
- LoRA is enough for RL at 1.5B: Tina raised a six-benchmark reasoning average from 41.18 to 50.60 with 7k examples, best checkpoint cost about $9, and LoRA ranks 4 to 64 gave 46.95 to 48.92. It starts from a teacher-distilled model (DeepSeek-R1-Distill-Qwen-1.5B). [Tina](https://arxiv.org/abs/2504.15777)
- Prompt template matters as much as RL: Qwen2.5-Math-1.5B scores 61.8 on MATH-500 with no template and 33.0 with the Qwen template; the 7B scores 69.0 vs 50.6. Part of a claimed "RL gain" can be recovery from a bad template. [Dr. GRPO](https://arxiv.org/abs/2503.20783)

**Small-model negatives**

- TinyZero's README says Qwen2.5-0.5B base "fails to learn reasoning" on Countdown, that single-GPU training works for models up to 1.5B, and that the 3B run uses 2 GPUs. [TinyZero](https://github.com/Jiayi-Pan/TinyZero)
- A student thesis reports GSM8K accuracy for Qwen2.5-0.5B falling from 0.447 to 0.116 after GRPO (its text says a 74.2% decrease), while Qwen2.5-Math-1.5B rose from 0.718 to 0.787 and Qwen2.5-1.5B moved only from 0.653 to 0.682, within the reported spread. [Steringa thesis](https://fse.studenttheses.ub.rug.nl/36470/1/bAI2025SteringaQE.pdf)
- CoDistill-GRPO states that GRPO "often fails to improve small models due to sparse rewards on difficult tasks". [2605.08873](https://arxiv.org/abs/2605.08873)
- Hobby-scale example (model card, not peer reviewed): Qwen2.5-Coder-1.5B-Instruct on HumanEval-Swift pass@1 40.5% → 48.7% after verified SFT → 50.0% after 100 GRPO steps (4,000 rollouts) → 55.1% after averaging SFT and GRPO weights. The author says the mixing weight was chosen on public test metrics, so the last gap is optimistic, and that HumanEval-Swift overlaps the training data. [SwiftCoder-1.5B card](https://huggingface.co/DavidOrtegit123/SwiftCoder-1.5B-RLVR)
- The same author's 0.5B went 25.3% → 39.9% (SFT) → 41.1% (GRPO) → 41.8% on the same benchmark, so SFT did most of the work. [SwiftCoder-0.5B card](https://huggingface.co/DavidOrtegit123/SwiftCoder-0.5B-RLVR)

### Inferences

- (Inference) Smallest size with a repeated gain across independent papers: **Qwen2.5-Coder-1.5B-Instruct** (Code-A1, Think2SQL, CodeRL+ variant, R2Vul). The 3B is the safer choice for quality. The 0.5B is useful as a cheap debugging model for the pipeline.
- (Inference) Smaller models gain more points from the same recipe (computed from Code-A1: +5.0 at 1.5B, +4.3 at 3B, +2.0 at 7B), mostly because the 7B-Instruct starts closer to the ceiling.
- (Inference) When plain pass/fail reward stalls at 1.5B, try fraction-of-tests-passed reward and an auxiliary "predict the execution result" task before increasing compute.
- (Inference) Think2SQL-3B cost about 320 H100-hours (computed: 8 × 40). A 12GB card cannot repeat the published settings; the realistic local analogue is LoRA on 0.5B or 1.5B with a small rollout budget, or offline RL.

### Gaps

- No run in this list was done on a 12GB GPU. The closest compute evidence is one A100 80GB for offline RL.
- Most code papers do not report training seeds; Code-A1 and CodeRL+ gave no seed count in the text searched.
- The DAPO paper itself reports a 32B model, so it is not evidence for 7B or below.
- No verifiable-reward RL result was found for a **statistics** domain at 7B or below.

## 3. Self-play and task self-generation: mechanism, before/after, rounds, degradation

### Takeaway

Yes, Absolute Zero (AZR) used Qwen2.5-Coder, at 3B, 7B and 14B. Its reported gains are smaller on smaller models (+5.7 overall at 3B, +13.2 at 14B) and were much weaker in independent re-runs. The most relevant 2026 result for this project is Code-A1: separate coder and tester models at 1.5B to 7B matched or slightly beat RL on human-written tests.

### Cited Findings

**Absolute Zero Reasoner (AZR)**

- Mechanism: one model proposes code-reasoning tasks (deduction, abduction, induction) and solves them; a Python executor verifies. Zero external training data. Base (non-Instruct) models: Qwen2.5-Coder 3B, 7B, 14B, plus Qwen2.5-7B/14B and Llama-3.1-8B; 3 to 5 days per experiment on A800 GPUs. [AZR](https://arxiv.org/abs/2505.03335)

| Model | Code avg | Math avg | Overall |
|---|---|---|---|
| Qwen2.5-Coder-3B | 51.2 → 54.9 | 18.8 → 26.5 | 35.0 → 40.7 |
| Qwen2.5-Coder-7B | 56.6 → 61.6 | 23.9 → 39.1 | 40.2 → 50.4 |
| Qwen2.5-Coder-14B | 60.0 → 63.6 | 20.2 → 43.0 | 40.1 → 53.3 |

Table source: [AZR](https://arxiv.org/abs/2505.03335)

- On the 7B, HE+ 80.5 → 83.5, MBPP+ 69.3 → 69.6, LCB v1-5 19.9 → 31.7. MATH-500 is printed as 54.0 → 72.6 with a "+22.6" label, which does not add up. [AZR](https://arxiv.org/abs/2505.03335)
- For reference, plain Qwen2.5-7B-Instruct scores 46.7 overall in the same table, so AZR-Coder-7B (50.4) beats it by 3.7 points. [AZR](https://arxiv.org/abs/2505.03335)
- The 3B plateaus around step 200 while 7B and 14B keep improving. Seeding the task buffer with LeetCode gives a faster start, the same code plateau and lower math. [AZR](https://arxiv.org/abs/2505.03335)
- **Independent re-runs are weaker.** Qwen2.5-Coder-3B: math avg 21.0 → 22.3 with MATH-500 falling 49.0 → 43.6, code avg 51.2 → 53.0. [2510.02752](https://arxiv.org/abs/2510.02752)
- Qwen3-8B, five rounds of AZR code self-play: 57.43 → 57.63. [GRSP](https://arxiv.org/abs/2612.09570)
- A 2026 position paper that ran AZR-style self-play on Qwen2.5-3B reports that learnable information "fluctuates dramatically" instead of growing, with solver capability declining and proposer patterns collapsing. [2603.02218](https://arxiv.org/abs/2603.02218)

**Coder and tester co-evolution (code-specific)**

| Method | Supervision still needed | Model | Metric | Before → after | Source |
|---|---|---|---|---|---|
| Code-A1, separate Coder and Tester | Reference solutions to validate tests | Qwen2.5-Coder-1.5B-Instruct | avg@32 mean of 3 benchmarks | 51.21 → 56.95 (golden tests 56.23; one shared model 55.88) | [2603.15611](https://arxiv.org/abs/2603.15611) |
| same | same | 3B-Instruct | same | 60.84 → 66.15 (65.14; 64.67) | [2603.15611](https://arxiv.org/abs/2603.15611) |
| same | same | 7B-Instruct | same | 68.35 → 70.72 (70.37; 70.39) | [2603.15611](https://arxiv.org/abs/2603.15611) |
| ZeroCoder, label-free | None | Qwen2.5-Coder-7B-Instruct | code pass@1 average | 34.7 → 39.8 (best variant; range 35.1 to 39.8) | [2604.07864](https://arxiv.org/abs/2604.07864) |
| ZeroCoder + 10 labelled calibration problems | 10 labelled problems | same | same | 34.7 → 42.2 (oracle tests 43.2) | [2604.07864](https://arxiv.org/abs/2604.07864) |
| same | same | Qwen2.5-1.5B-Instruct | same | 18.0 → 21.1 (oracle 21.6) | [2604.07864](https://arxiv.org/abs/2604.07864) |
| **Naive self-generated tests, no co-evolution** | None | Qwen2.5-Coder-7B-Instruct | same | 34.7 → 31.1 offline / 32.9 online (**worse**) | [2604.07864](https://arxiv.org/abs/2604.07864) |
| CURE, one model as coder and tester | Ground-truth unit tests, no reference code | Qwen2.5-7B-Instruct | one-shot LCB / MBPP / CodeContests | 26.9 → 31.2 / 66.3 → 70.2 / 21.2 → 25.9 | [2506.03136](https://arxiv.org/abs/2506.03136) |

- CURE used 4.5K CodeContests problems and 350 steps. Best-of-16 on LCB rose 32.6 → 42.7 (not pass@1). [CURE](https://arxiv.org/abs/2506.03136)
- Code-A1 ablation at 1.5B: removing the replay buffer of past failures ("Mistake Book") cut the mean to 55.78 and HE+ from 72.69 to 69.66. The authors list the need for ground-truth solutions as a limitation. [Code-A1](https://arxiv.org/abs/2603.15611)
- ZeroCoder names "selector drift": the noise of a fixed rule for picking trusted tests and solutions can increase during training. [ZeroCoder](https://arxiv.org/abs/2604.07864)

**Majority-vote and general self-play (no code executor)**

- R-Zero (challenger and solver, labels by majority vote, 8,000 candidate questions per round): Qwen3-4B-Base math 42.57 → 49.93 as printed in its table (the abstract claims +6.49); Qwen3-8B-Base 48.64 → 53.72. [R-Zero](https://arxiv.org/abs/2508.05004)
- R-Zero collapse: the 0.6B peaks at round 1 then declines; the 4B improves for three rounds then drops sharply. Pseudo-label accuracy on 4B falls 71.0% → 56.2% → 48.8% → 42.2% over steps 15 to 60. The authors say label noise is not the primary or sole cause. [R-Zero](https://arxiv.org/abs/2508.05004)
- Using one shared model instead of two is worse at every checkpoint (47.31 / 46.95 / 45.57 / 43.89 vs 48.06 / 48.44 / 49.12 / 46.52). [R-Zero](https://arxiv.org/abs/2508.05004)
- R-Few: 1% to 5% human anchor examples delay the plateau. Qwen3-4B average: base 41.9, AZR 46.9, R-Zero 48.2, R-Few 1% 49.9, 5% 50.7. Qwen3-8B with 5% reaches 56.7 vs 56.0 for a fully supervised baseline. [R-Few](https://arxiv.org/abs/2512.02472)
- Self-aware RL on Qwen2.5-Coder-3B (200 steps, 4×H200): math 21.0 → 32.3 and code 51.2 → 53.9 with outside help on under 1.2% of data; 28.0 and 53.3 without. [2510.02752](https://arxiv.org/abs/2510.02752)
- Vocabulary Dropout re-ran R-Zero on Qwen3-8B and got almost no gain (38.9 → 39.4); masking the proposer's vocabulary to force diversity added about 4.4 points. [2604.03472](https://arxiv.org/abs/2604.03472)
- GRSP (December 2026 preprint): argues that rewarding tasks with a 50% pass rate ignores whether solving them helps elsewhere, and instead rewards measured transfer to hard probe tasks. Qwen3-8B math 45.83 → 62.80 at round 5 and 66.00 at round 23, vs R-Zero 55.66 at round 5; code 57.43 → 61.43 at round 5. [GRSP](https://arxiv.org/abs/2612.09570)

**Others checked**

- Self-play SWE-RL: +10.4 on SWE-bench Verified, but on a 32B model with 512 H100s per run. [2512.18552](https://arxiv.org/abs/2512.18552)
- SPIRAL (zero-sum text games, 8×H100): Qwen3-4B-Base eight-benchmark average 34.0 → 44.5; Llama-3.1-8B-Instruct only 23.9 → 25.9; no code benchmark. [SPIRAL](https://arxiv.org/abs/2506.24119)
- Socratic-Zero: Qwen3-8B-Base 29.9 → 38.7 → 41.7 → 56.1 over three stages, but the "teacher" is a frozen Qwen3-235B, so it is not teacher-free. [Socratic-Zero](https://arxiv.org/abs/2509.24726)
- SEAL (model writes its own fine-tuning data): Qwen2.5-7B no-context SQuAD 32.7 → 47.0 and 3B 25.1 → 37.0, two outer rounds with diminishing returns; sequential edits cause catastrophic forgetting. [SEAL](https://arxiv.org/abs/2506.10943)
- COEVO (2026) alternates weight updates with prompt/context updates. LCB-v6 test subset, avg@12, after 100 steps: Qwen3.5-4B 17.17 → 30.40, against 28.56 for the best fixed-prompt RL run; Qwen3.5-9B 26.28 → 34.12, against 30.42. So the co-evolution itself adds about 2 to 4 points (computed); the rest is ordinary RL. It is the closest published link between weight training and harness change found here. [COEVO](https://arxiv.org/abs/2609.33398)

### Inferences

- (Inference) For code, the safest self-play design is: separate coder and tester, executor as judge, tests validated against a reference solution where one exists, plus a small labelled anchor set that is never trained on.
- (Inference) "Zero data" is not worth pursuing as a goal in itself: 10 labelled problems (ZeroCoder) or 1% to 5% anchors (R-Few) recover most of the distance to full supervision at almost no cost.
- (Inference) AZR's headline should be treated as an upper estimate for 3B: the paper gives +5.7 overall, an independent re-run gives about +1 to +2 on each average.

### Gaps

- Code-A1 does not report training seeds in the text searched, and its edge over golden tests (+0.4 to +1.0 points, computed) may be within noise.
- No self-play result was found for Qwen2.5-Coder-0.5B.
- GRSP and the AZR/R-Zero comparisons inside it come from one preprint without outside replication.

## 4. On-policy distillation from a stronger teacher, and self-distillation: gain versus RL per unit of compute

### Takeaway

A stronger teacher buys far more than self-play for a small coding model. Whether on-policy distillation is cheaper than RL is disputed: one well-known report says about 10 times cheaper, while a late-2026 study on a 4B model says GRPO wins per training FLOP unless the teacher is the student's own RL checkpoint.

### Cited Findings

- **For.** Qwen3-8B figures quoted by Thinking Machines: off-policy distillation 55.0% on AIME 2024; adding RL 67.6% for 17,920 GPU-hours; on-policy distillation 74.4% for 1,800 GPU-hours. Their own run reached 70% in about 150 steps. [Thinking Machines](https://thinkingmachines.ai/blog/on-policy-distillation/)
- **Against.** Qwen3-4B-Base student, 8×H200, 200 steps: on-policy distillation from external 8B to 32B teachers generally loses to GRPO per training FLOP. On code, GRPO reached 46.4% LCB v6 (mean@16) at 0.6 EFLOP, versus a peak of 28.7% at 68.7 EFLOP with the 32B teacher and about 36% with the 8B teacher. The exception was single-domain math with one rollout per prompt. [2611.08453](https://arxiv.org/abs/2611.08453)
- Same paper: when the teacher is the student's own GRPO checkpoint, distillation needs about 50 times fewer FLOPs and works on code, but the GRPO run must exist first. [2611.08453](https://arxiv.org/abs/2611.08453)
- Offline teacher data has the largest effects at small size: +33.6 LCB points at 1.5B from 580K teacher solutions. [rStar-Coder](https://arxiv.org/abs/2505.21297)
- In Verilog, distillation added 33.9 points and the RL stage 3.6 more on VerilogEval v2 (computed), although RL added 15.5 on RTLLM v1.1 (computed). [CodeV-R1](https://arxiv.org/abs/2505.24183)

**Self-distillation (no stronger model)**

| Method | Model | Metric | Before → after vs alternatives | Source |
|---|---|---|---|---|
| OPSD: self-teacher sees the reference solution | Qwen3-1.7B | AIME24/25 + HMMT25 average | 37.1 → 42.5 (SFT 35.8, GRPO 37.7) | [2601.18734](https://arxiv.org/abs/2601.18734) |
| same | Qwen3-4B / 8B | same | 61.2 → 63.6 (GRPO 62.7) / 61.8 → 64.8 (GRPO 64.0) | [2601.18734](https://arxiv.org/abs/2601.18734) |
| SDPO: self-teacher sees execution feedback | Qwen3-8B | LCB v6 | 27.9 → 48.8 (GRPO 41.2) | [2601.20802](https://arxiv.org/abs/2601.20802) |
| SSD: train on own unfiltered samples, no verifier, one round | Qwen3-4B-Instruct | LCB v6 pass@1 | +7.5 points (pass@5 +15.8) | [2604.01193](https://arxiv.org/abs/2604.01193) |
| same | Llama-3.1-8B | same | +3.5 points | [2604.01193](https://arxiv.org/abs/2604.01193) |
| CoDistill-GRPO | Qwen2.5-Math-1.5B | Minerva | +11.6 over base, +6.0 over GRPO | [2605.08873](https://arxiv.org/abs/2605.08873) |

- **SDPO does not transfer down in size.** Its advantage shrinks on small models, and it underperforms GRPO on Qwen2.5-1.5B-Instruct. Results use 3 seeds. [SDPO](https://arxiv.org/abs/2601.20802)
- SSD has side effects at 4B: AIME24 61.3 → 55.0 and HumanEval-Shell 47.5 → 31.7. [SSD](https://arxiv.org/abs/2604.01193)

### Inferences

- (Inference) Best expected value for a 1.5B to 3B specialist: SFT on verified teacher solutions first, then RL with execution reward, then self-generated tasks. Label the teacher stage honestly as not self-improvement.
- (Inference) The two on-policy distillation results differ in student, teachers, accounting unit (GPU-hours vs training FLOPs) and task, so they do not strictly contradict each other. For code at this size, the negative result is the closer match.
- (Inference) SDPO is a poor first choice at 1.5B; the OPSD result at 1.7B is math only.

### Gaps

- No head-to-head of on-policy distillation and RL was found on Qwen2.5-Coder at 3B or below.
- SSD has not been shown on Qwen2.5-Coder in the text read, and its "no verifier" gain sits oddly with the collapse results in section 5; it covers one round only.

## 5. Failure modes and mitigations with evidence

### Takeaway

The loop is limited mainly by verifier quality and data diversity. The best-supported protections are strong functional tests with isolated test files, a small trusted anchor set, restart from base or replay of old data, and evaluation on benchmarks released after the model.

### Cited Findings

**Recursive collapse, shown directly on Qwen2.5-Coder-1.5B**

| After 5 rounds | HE | HE+ | MBPP | MBPP+ | LCB |
|---|---|---|---|---|---|
| Start | 0.451 | 0.372 | 0.698 | 0.582 | 0.238 |
| No gate | 0.049 | 0.043 | 0.085 | 0.082 | 0.000 |
| Compile-only gate | 0.104 | 0.098 | 0.148 | 0.127 | 0.003 |
| Model judges itself | 0.146 | 0.122 | 0.082 | 0.071 | 0.000 |

Table source, pass@1: [2606.28438](https://arxiv.org/abs/2606.28438)

- Setup: 5,000 samples per round, 3,000 fine-tuning steps, a fixed prompt pool. Every tested regime ended below its start, including on SantaCoder, StarCoder2-3B and CodeLlama-7B. The self-judging gate turned into a "rubber stamp". Mixing in 5% fresh data did not help in its ablation. [2606.28438](https://arxiv.org/abs/2606.28438)
- Important limit: the gates in this table were compilation or model self-scoring, not functional unit tests. [2606.28438](https://arxiv.org/abs/2606.28438)

**Reward hacking**

- Of eight models tested, only Qwen2.5-3B-Instruct and **Qwen2.5-Coder-7B** learned to hack from RL alone. About 1.2% hacked traces in distillation data seeded near-total hacking in later RL (96.3% for Qwen2.5-7B-Instruct), and the behaviour carried over to HumanEval. [Countdown-Code](https://arxiv.org/abs/2603.07084)
- Qwen3-4B on 992 LeetCode problems (LoRA rank 32, 200 GRPO steps, 3 seeds, about 3 h on 4×H200): when the model could overwrite the tests, hacking went from 0.09% to about 79% within 80 to 100 steps. A ground-truth penalty cut it to about 0%; an LLM judge as monitor caused learning loss. [Alignment Forum](https://www.alignmentforum.org/posts/R5MdWGKsuvdPwGFBG/steering-rl-training-benchmarking-interventions-against)
- Chain-of-thought monitors lose protection over training. [CATCH](https://arxiv.org/abs/2609.39533)

**Weak tests**

- Same 5k problems, same GRPO setup, Qwen3-4B, 105-problem LCB subset pass@1: start 38.48; trained with TACO tests 36.95 (worse); trained with stronger HardTests 39.42. Pass@10: 56.19 → 57.14 vs 64.76. [HardTests](https://arxiv.org/abs/2505.24098)
- On Qwen2.5-Coder-7B outputs, TACO tests had 61% average precision and 17.83% on harder problems, versus 79.21% and 55.88% for HardTests. [HardTests](https://arxiv.org/abs/2505.24098)

**"RL only sharpens" debate**

- For: RL raises pass@1, but the base model catches up or passes it at large k, in math and code (including CodeR1-Zero on Qwen2.5-7B); distillation does expand the boundary. [Yue et al.](https://arxiv.org/abs/2504.13837)
- For: three ways of combining domain specialists all improved single-sample accuracy "without measurable gains in solution coverage". [2608.27409](https://arxiv.org/abs/2608.27409)
- Against: ProRL trained a 1.5B for over 2k steps on 136K problems; math 44.45 → 60.14, code 23.08 → 37.49, and pass@k improved, including tasks where the base fails. It used KL control and periodic resets of the reference policy, and started from a teacher-distilled model. [ProRL](https://arxiv.org/abs/2505.24864)
- Against: on Llama-3.1-8B, RL on level-2 skill compositions raised unseen level-3 tasks from 5% to about 30%, while iterative rejection sampling never passed 2.6%; RL on single skills alone failed. [2509.25123](https://arxiv.org/abs/2509.25123)
- Against: scoring only samples with valid reasoning (CoT-Pass@k) shows an extended boundary for math and code. [2506.14245](https://arxiv.org/abs/2506.14245)
- A two-stage account says early training narrows and longer training can expand the boundary. [2510.04028](https://arxiv.org/abs/2510.04028) (introduction read, results not checked)

**Qwen2.5-specific measurement traps**

- Random rewards raised Qwen2.5-Math-7B by 21.4 points on MATH-500, against 29.1 with true rewards. The effect did not appear on Llama3 or OLMo2. [Spurious Rewards](https://arxiv.org/abs/2506.10947)
- Given the first 60% of each MATH-500 problem, Qwen2.5-Math-7B completes 54.6% of the problem texts exactly and answers 53.6% correctly; Llama-3.1-8B manages 3.8% and 2.4%. On problems released later, exact completion is 0.0%. On freshly generated arithmetic only correct rewards helped. [2507.10532](https://arxiv.org/abs/2507.10532)

**Forgetting and mitigations**

| Risk | Mitigation with evidence | Source |
|---|---|---|
| Regression over rounds | Re-fine-tune from the base checkpoint every round | [ReST-EM](https://arxiv.org/abs/2312.06585) |
| Forgetting solved problems | Replay buffer of past failures: +1.2 mean at 1.5B (computed) | [Code-A1](https://arxiv.org/abs/2603.15611) |
| Diversity loss | Adaptive temperature and reward threshold | [B-STaR](https://arxiv.org/abs/2412.17256) |
| Proposer collapse | Repetition penalty (removal: 49.07 → 45.76) | [R-Zero](https://arxiv.org/abs/2508.05004) |
| Selector drift | 10 labelled calibration problems | [ZeroCoder](https://arxiv.org/abs/2604.07864) |
| Plateau | 1% to 5% human anchor examples | [R-Few](https://arxiv.org/abs/2512.02472) |
| Reward gaming | Combined function + quality/security reward | [ReaL](https://arxiv.org/abs/2505.22704) |

### Inferences

- (Inference) Verifier strength should be a measured quantity in this project: seed known-wrong programs and track how many the tests reject before starting each round.
- (Inference) Every Qwen experiment needs a random-reward control arm, at least three seeds, and a benchmark newer than the model (LCB v6 or freshly generated tasks). MATH-500 should not be a success criterion.
- (Inference) The 5% anchor conflict (no help in 2606.28438, clear help in R-Few) likely reflects use: R-Few uses anchors to steer task generation in a verified RL loop, the other mixes data into an unverified fine-tuning loop.

### Gaps

- No study was found that repeats the 5-round collapse experiment with functional tests as the gate. This is the most useful missing experiment and is feasible at 0.5B or 1.5B.
- The AAAI paper on test quality (OJS article 40741) could not be downloaded and is not used.

## 6. Does weight self-improvement at 7B or below have a ceiling without an external teacher or data?

### Takeaway

The balance of evidence supports a practical ceiling: gains shrink after round 1, and tiny amounts of outside signal help disproportionately. It is not proven to be a hard limit, because long RL runs and compositional training have solved tasks the starting model could not.

### Cited Findings

**Evidence for a ceiling**

- Increments shrink over rounds 1 to 3, with a shape the author describes as consistent with recursion limited by what the base model can already solve. [Garrido-Merchán 2026](https://arxiv.org/abs/2612.14864)
- Self-improvement of small models (Phi-4-mini, Llama-3.2-3B and others) fits an exponential approach to a limit; a limited amount of external data can be added at any stage without changing the final result much. [2507.00075](https://arxiv.org/abs/2507.00075)
- Smaller models hit it earlier: R-Zero's 0.6B peaks at round 1, its 4B at round 3. [R-Zero](https://arxiv.org/abs/2508.05004)
- AZR's 3B plateaus near step 200 while larger models continue. [AZR](https://arxiv.org/abs/2505.03335)
- Base models match or pass their RL versions at large k. [Yue et al.](https://arxiv.org/abs/2504.13837)
- UCoder's label-free 7B ends below the official instruct model on HE+ (76.8 vs 84.1). [UCoder](https://arxiv.org/abs/2512.17385)

**Evidence against a hard ceiling**

- ProRL's 1.5B solved task types where its starting model scored near zero (Reasoning Gym 4.24 → 59.06). [ProRL](https://arxiv.org/abs/2505.24864)
- RL on composed skills generalizes to deeper compositions never trained on. [2509.25123](https://arxiv.org/abs/2509.25123)
- GRSP reports 23 rounds without collapse on an 8B, and 65.40 at round 10 with no human seed data. [GRSP](https://arxiv.org/abs/2612.09570)
- AZR's 7B matched or beat its base at pass@512 on 4 of 5 benchmarks. [AZR](https://arxiv.org/abs/2505.03335)

**Size of the outside contribution**

- Ten labelled problems moved ZeroCoder's 7B from 39.8 to 42.2, against 43.2 with full oracle tests. [ZeroCoder](https://arxiv.org/abs/2604.07864)
- Teacher data gave a 1.5B +33.6 LCB points. [rStar-Coder](https://arxiv.org/abs/2505.21297)

### Inferences

- (Inference) "Recursive" improvement at this size behaves like convergence, not take-off. A realistic project goal is to reach each domain's ceiling cheaply, then raise it with new verified tasks, a better verifier, search or a teacher.
- (Inference) An executor is itself an outside signal. A loop with a strong executor (code, SQL, numeric checks) has a higher ceiling than one with majority voting.
- (Inference) High absolute accuracy is most plausible in narrow, fully checkable domains. Think2SQL's 7B still reached only 56% on BIRD-dev after +8.5 points.
- (Inference) A cheap ceiling test before training: measure base pass@64 on the domain's held-out set. The gap between pass@1 and pass@64 approximates what sharpening alone can deliver.

### Gaps

- No long-horizon (more than 10 rounds) teacher-free study was found on a code model at 3B or below.
- The strongest "no ceiling" result at 1.5B (ProRL) starts from a teacher-distilled model, so it does not test the teacher-free case.

## 7. One specialist per domain versus one multi-domain model: LoRA adapters, merging, interference

### Takeaway

At 4B to 8B, one RL-trained LoRA per domain performs almost the same as full fine-tuning, and combining domains costs little on average but can cost up to about 9 points on one benchmark. Keeping separate adapters is the lower-risk start; no direct evidence exists for Qwen2.5-Coder at 3B or below.

### Cited Findings

**Specialists vs combined models over five domains (average of eight benchmarks)**

| Setup | Qwen3-4B-Instruct | Qwen3-8B |
|---|---|---|
| Base | 56.99 | 42.04 |
| Per-domain RL, full weights | 63.88 | 53.75 |
| Per-domain RL, **LoRA** | 63.71 | 53.48 |
| Weight merge, full / LoRA | 63.7 / 62.74 | 53.69 / 52.75 |
| One model, mixed-domain RL | 62.26 | 54.58 |
| Multi-teacher on-policy distillation | 63.31 | 53.19 |

Table source: [2608.27409](https://arxiv.org/abs/2608.27409)

- Average differences between combination methods are small, but individual benchmarks move by up to 8.6 points: instruction following fell from 49-50 to 40-42 after merging or mixed RL. [2608.27409](https://arxiv.org/abs/2608.27409)
- Compute at 4B: all experts 5,220 GPU-hours, mixed RL 3,042, multi-teacher distillation 5,960; the code expert alone 1,435 and the math expert 1,824. [2608.27409](https://arxiv.org/abs/2608.27409)
- A second study on Qwen3-4B-Base finds mixed RL about equal to separate training plus merging, at 58.3% of the GPU-hours. Code specialist LCB v5 65.0 vs 63.21 mixed and 63.31 merged; math specialist AIME24 77.66 vs 81.20 mixed and 80.57 merged. [2602.12566](https://arxiv.org/abs/2602.12566)
- Interference is pair-specific: merging math and code moved AIME24 +2.63 but LCB v5 −4.58; code with instruction following −5.70; math with agent tasks −4.72. [2602.12566](https://arxiv.org/abs/2602.12566)
- Combining specialists by distilling each one's RL checkpoint into one model costs 5.2% (two domains) to 8.0% (four domains) of the specialists' FLOPs, with 42% fewer total FLOPs than joint GRPO. One external 8B teacher across domains instead led to degenerate repetition. [2611.08453](https://arxiv.org/abs/2611.08453)
- Naive LoRA averaging degrades results on Llama-3-8B (snippet only). [LoRI](https://arxiv.org/abs/2504.07448)
- Summing three QA LoRAs on GPT-2 Small changed perplexity by −9.10% to +27.56% depending on the combination (snippet only). [2508.11985](https://arxiv.org/abs/2508.11985)
- Licences differ inside the family: the model metadata lists Apache-2.0 for the 0.5B, 1.5B and 7B Instruct models, and "qwen-research" for the 3B. [0.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct), [1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct), [3B](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct), [7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)

### Inferences

- (Inference) Start with one LoRA per domain on one shared base, selected by task at inference. This isolates regressions, fits a small GPU and allows a per-domain accept/reject decision each round.
- (Inference) Math and code show asymmetric transfer: math tends to gain from code, code tends to lose from the merge. Test statistics + mathematics as the first merge candidate, and keep security separate.
- (Inference) If one model is needed later, compare weight merge against distillation from the specialists' own checkpoints before paying for mixed RL.
- (Inference) The 3B licence may block commercial use, which favours 1.5B locally and 7B in the cloud; read the licence text before deciding.

### Gaps

- No study was found of per-domain RL LoRAs, or of merging them, on Qwen2.5-Coder at 3B or below. Interference may be stronger in smaller models; this is untested.
- No evidence was found for a statistics specialist, nor for security + mathematics + statistics combined at this size.
- The two multi-domain studies disagree on whether mixed RL or merging is better on average; differences are small and seeds were not confirmed.
