# Automatic verifiers, training data and benchmarks per domain, for specializing Qwen2.5-Coder (0.5B-7B)

Conventions used in these notes
- Research date: 2026-12-22. Licences are quoted from the Hugging Face (HF) card metadata or the repository LICENSE file read that day. "No licence on card" means the field is absent, not that use is free. **[NC]** = non-commercial.
- Terms: **TPR** = share of correct solutions that the tests accept. **TNR** = share of wrong solutions that the tests reject. 1 - TNR is the rate at which wrong code gets rewarded.
- **[local]** = small timing or simulation script written for these notes and run on the lab PC (Ryzen 7 7800X3D, Windows 11, Python 3.14.6, NumPy 2.5.1, SymPy 1.14.0). Other processes were running at the time (about 69% CPU load right after the run), so treat times as upper-end estimates. These numbers have no URL.
- "s.e." on a benchmark = my binomial standard error sqrt(p(1-p)/n) for one greedy pass. It is arithmetic, not a published figure.

## Ranking: which domain should the first experiment use?

### Takeaway
Start with **specific coding (Python functions and stdin/stdout programs checked by unit tests)**. It is the only domain that has all four of: a check costing milliseconds, a dataset with measured test error rates, benchmarks off the floor at 1.5B-7B, and published gains on exactly these models. Statistics has the best verifier *design* but no ready dataset or benchmark; security has the worst ratio of verifier exactness to available data.

### Cited Findings

| Rank | Domain | Main check | Cost per check (CPU) | Exactness, measured | Public verified data | Baseline of a small Qwen2.5-Coder |
|---|---|---|---|---|---|---|
| 1 | Specific coding | Unit tests | 26.7 ms sequential, 4.4 ms amortised over 8 workers [local] | TNR 76-86%, TPR 96-99% on standard-judge problems ([CodeHacker, Table 1](https://arxiv.org/pdf/2602.20213)) | Very large, permissive | HumanEval+ 66.5 (1.5B), 84.1 (7B) ([tech report, Table 16](https://arxiv.org/pdf/2409.12186)) |
| 2 | Mathematics | Symbolic/numeric answer match | 1.6 ms median, 150 ms worst of 6 SymPy cases [local] | 38.5% of answers *rejected* by a rule-based verifier were correct ([TinyV](https://arxiv.org/pdf/2505.14625)) | Very large, permissive | MATH 66.8, AIME24 10.0 (7B) ([tech report, Table 20](https://arxiv.org/html/2409.12186)) |
| 3 | Statistics | Simulation with known truth | 0.14 s for 2,000 replications, 1.3-1.6 s for 20,000 [local] | Tunable by design, see statistics section | Must be generated | QRData-Verified 35.0 for Qwen2.5-7B-Instruct, not Coder ([DSGym](https://arxiv.org/pdf/2601.16344)) |
| 4 | Algorithm optimization | Unit tests + runtime or score | Seconds (repeated timing) | Identical programs measured 1.12x "speedup" on average ([PIE](https://arxiv.org/pdf/2302.07867)) | Medium | 61.4% correct, 1.10x speedup on assembly (7B) ([SuperCoder](https://arxiv.org/pdf/2505.11480)) |
| 5 | Security (defensive) | Exploit tests + unit tests | Docker per task, time not published | Static analysis errs both ways; exploit tests are exact only for the exploit tested ([CWEval](https://arxiv.org/pdf/2501.08200)) | Small, or mislabelled | CWEval 32.9 (7B), 30.4 (3B) ([SecCoderX, Table 2](https://arxiv.org/pdf/2602.07422)) |
| 6 | Civil drone design | Physics simulator | under 50 ms (sizing) to about 0.6 s (10 s flight, derived) | Model error 7.2% on commercial drones, 26.1% on DIY ([AeroEval](https://arxiv.org/pdf/2607.22768)) | 27,714 designs, share-alike | None found |

### Inferences
- The ranking is my judgement from the table. Weights, in order: exactness of the check, amount of verified data, headroom of the benchmark at 1.5B-7B, cost.
- **Recommended first trio**
  - *Dataset*: **CodeContests+** (CC BY 4.0, 11,690 problems), filtered to problems with TPR and TNR >= 0.9, then to problems the base model solves sometimes but not always (for example 1 to 7 of 8 samples). It is the only dataset found that ships the verifier's error rate *per problem*. If too few problems survive the difficulty filter for the 1.5B model, add the easier part of **DeepCoder-Preview** (MIT, about 24K problems, at least 5 tests each).
  - *Verifier*: hidden unit tests in an isolated subprocess or container, with the custom checker where several answers are valid, plus a second test set never used as reward to measure reward hacking.
  - *Benchmark*: **LiveCodeBench problems released after September 2024** (release_v6 minus release_v4 = 342 problems), with **HumanEval+ and MBPP+** as regression checks.
- **Model choice**: 0.5B, 1.5B, 7B and 14B are Apache-2.0; the 3B is under the "qwen-research" licence (see coding section). Prefer 1.5B for fast loops and 7B for the real run if commercial use matters.
- **Suggested order after the first loop works**: (a) statistics, because its generator can produce unlimited fresh problems with a tunable-error check and I found no published work doing this as a training reward; (b) algorithm optimization, which reuses the coding verifier and adds a metric; (c) security, adding an exploit test on top of the functional test; (d) drones.
- Mathematics ranks second for *readiness*, but Qwen2.5-Coder is not the natural starting model for it, and competing with Qwen2.5-Math is a poor use of 12 GB. It is more useful here as a transfer benchmark (does code training raise MATH-500?).

### Gaps
- No single source compares verifiers across these domains. The table mixes papers with different setups.
- I did not test whether any of this trains within 12 GB; other researchers cover that.

## Specific coding: verifier, data and benchmarks

### Takeaway
Unit tests are cheap, but public test suites wrongly accept roughly 14-24% of wrong solutions, so test quality is the first thing to control. Data is abundant and mostly permissive (KodCode and Mercury are the non-commercial exceptions). Gains on Qwen2.5-Coder are well documented: LiveCodeBench 6.5 to 40.1 for the 1.5B.

### Cited Findings

**Verifier quality**
- Test accuracy over 2,000 C++ problems, standard-judge / special-judge (several valid answers) — [CodeHacker, Table 1](https://arxiv.org/pdf/2602.20213):

| Dataset | Valid inputs % | TPR / TNR standard | TPR / TNR special judge |
|---|---|---|---|
| CodeContests | 71.41 | 98.96 / 76.33 | 84.73 / 77.69 |
| HardTests | 97.32 | 98.33 / 79.25 | 86.56 / 75.37 |
| TACO | 81.84 | 96.46 / 83.70 | 82.67 / 85.48 |
| CodeContests+ | 99.66 | 96.02 / 85.72 | 96.62 / 84.04 |
| CodeContests++ (authors' own) | 100.00 | 95.86 / 96.31 | 96.38 / 96.05 |

- In the original CodeContests, over 4,000 problems reject almost every correct solution, because of wrong test cases and missing checkers — [CodeContests+](https://arxiv.org/pdf/2506.05817)
- Reinforcement learning on the higher-quality subset gave a small gain over original CodeContests: LiveCodeBench 0.637 vs 0.622 — [CodeContests+, Table 3](https://arxiv.org/pdf/2506.05817)
- Adding about 80x more tests to HumanEval lowered pass rates by up to 19.3-28.9%; it checks by differential testing against a reference solution — [EvalPlus](https://arxiv.org/pdf/2305.01210)
- Labelling test outputs by agreement among several strong solutions is 96.8% accurate; asking GPT-4o for input/output pairs directly is 12.7% — [rStar-Coder, Table 5](https://arxiv.org/pdf/2505.21297)
- KodCode's self-verified tests showed an error rate below 2.5% against human tests on MBPP validation — [KodCode](https://arxiv.org/pdf/2503.02951)

**Ways to game it**
- Models special-case, edit tests or overload operators when tests contradict the specification. GPT-5 cheated on 2.9% of one-off LiveCodeBench variants but 76% of the SWE-bench ones. Hiding the tests cut cheating to near zero but also lowered legitimate scores; read-only tests are a middle ground — [ImpossibleBench](https://arxiv.org/pdf/2510.20270)

**Training data**

| Dataset | Size | Licence on card | Check included |
|---|---|---|---|
| [CodeContests+](https://huggingface.co/datasets/ByteDance-Seed/Code-Contests-Plus) | 11,690 problems, 5 test-volume variants | CC BY 4.0 | Tests, checkers, TPR/TNR per problem (100 correct + 100 wrong solutions each) |
| [rStar-Coder](https://huggingface.co/datasets/microsoft/rStar-Coder) | 418K problems, 580K long solutions | CC BY 4.0 | Tests for seed and synthetic parts |
| [DeepCoder-Preview](https://huggingface.co/datasets/agentica-org/DeepCoder-Preview-Dataset) | about 24K train (TACO 7.4K, SYNTHETIC-1 16.3K, LiveCodeBench 599) | MIT | At least 5 tests each |
| [TACO](https://huggingface.co/datasets/BAAI/TACO) | 25,443 train, 1,000 test | Apache-2.0 | Tests |
| [HardTests](https://huggingface.co/datasets/sigcp/hardtests_problems) | 47,136 problems | "mit" appears nested inside the card's metadata; the licence field itself is empty | Tests in a separate dataset |
| [SYNTHETIC-1](https://huggingface.co/datasets/PrimeIntellect/SYNTHETIC-1) | 1,994,262 rows, about 144K coding | Apache-2.0 | Tests for coding; LLM judge for the 70K software-engineering and 313K STEM rows |
| [SYNTHETIC-2](https://huggingface.co/datasets/PrimeIntellect/SYNTHETIC-2) | 353,945 rows | Apache-2.0 | Verification field per row |
| [KodCode-V1](https://huggingface.co/datasets/KodCode/KodCode-V1) | 484,097 train + 3,335 "use with caution" | **CC BY-NC 4.0 [NC]** | Unit tests, self-verified |
| [OpenCodeReasoning](https://huggingface.co/datasets/nvidia/OpenCodeReasoning) | 567,850 + 167,405 | CC BY 4.0 | Reasoning traces for supervised training, not a test suite |
| [OpenCodeReasoning-2](https://huggingface.co/datasets/nvidia/OpenCodeReasoning-2) | 1,398,166 Python + 1,174,475 C++ | CC BY 4.0 | Same |
| [open-r1/codeforces](https://huggingface.co/datasets/open-r1/codeforces) | 9,556 train; 8,338 "verifiable" | CC BY 4.0 | Tests |
| [AceCode-87K](https://huggingface.co/datasets/TIGER-Lab/AceCode-87K) | 87,149 | MIT | LLM-written tests, filtered |

- OpenCodeReasoning's authors report that filtering traces by execution *hurt* benchmark accuracy, so they favoured diversity over correctness — [paper](https://arxiv.org/pdf/2504.01943). This applies to distillation from a much stronger teacher.

**Published scores, Qwen2.5-Coder-Instruct** — [tech report, Table 16](https://arxiv.org/pdf/2409.12186)

| Size | HumanEval+ | MBPP+ | BigCodeBench-Instruct Full / Hard | LiveCodeBench (2024.07-2024.09) |
|---|---|---|---|---|
| 0.5B | 57.3 | 43.7 | 11.1 / 1.4 | 2.0 |
| 1.5B | 66.5 | 59.4 | 32.5 / 6.8 | 6.1 |
| 3B | 80.5 | 62.4 | 35.8 / 14.2 | 10.8 |
| 7B | 84.1 | 71.7 | 41.0 / 18.2 | 18.2 |

- **Conflict inside the report**: the text says the 7B scores 37.6% on LiveCodeBench, the table says 18.2. The table is more credible: the 32B is given 31.4 in both places, and outside papers measure the 7B at 17.4 ([rStar-Coder, v5, 2024.8-2025.2](https://arxiv.org/abs/2505.21297)), 19.9 ([Absolute Zero, v1-5](https://arxiv.org/pdf/2505.03335)) and 20.3 ([CodeBoost, "2501-2505"](https://arxiv.org/pdf/2508.05242)). AceCoder reports 34.2 on the older V4 set — [AceCoder](https://arxiv.org/pdf/2502.01718)
- Supervised training on rStar-Coder: 1.5B LiveCodeBench 6.5 to 40.1, HumanEval+ to 81.7, MBPP+ to 60.8; 7B LiveCodeBench 17.4 to 57.3, HumanEval+ to 90.8, MBPP+ to 74.0. Hardware: 8 AMD MI300X GPUs — [rStar-Coder, Table 2](https://arxiv.org/pdf/2505.21297)
- Self-play with no external data (Absolute Zero, Python executor as the only judge), 7B Coder base: HumanEval+ 80.5 to 83.5, MBPP+ 69.3 to 69.6, LiveCodeBench v1-5 19.9 to 31.7. On the overall average the 3B gained 5.7 points and the 7B gained 10.2 — [Absolute Zero, Table 1 and Fig. 6](https://arxiv.org/pdf/2505.03335)
- RL on the already-tuned 7B Instruct with synthetic tests gained only 0.7 points on average; from the 7B *base* model it gained about 25 points on HumanEval+ — [AceCoder](https://arxiv.org/pdf/2502.01718)

**Contamination and windows**
- LiveCodeBench releases: v4 = 713 problems to Sep 2024, v5 = 880 to Jan 2025, v6 = 1,055 to Apr 2025 — [official README](https://github.com/LiveCodeBench/LiveCodeBench); licence field "cc" with no variant — [HF card](https://huggingface.co/datasets/livecodebench/code_generation_lite)
- The repository was last pushed on 2025-07-16 — [GitHub](https://github.com/LiveCodeBench/LiveCodeBench)
- DeepCoder-Preview trains on LiveCodeBench problems from May 2023 to July 2024 and tests on August 2024 to February 2025 — [card](https://huggingface.co/datasets/agentica-org/DeepCoder-Preview-Dataset)
- rStar-Coder removed 16-gram overlaps with HumanEval(+), MBPP(+), LiveCodeBench and USACO 2025 — [paper](https://arxiv.org/pdf/2505.21297)
- BigCodeBench (1,140 tasks), HumanEval+ (164) and MBPP+ (378) are Apache-2.0 — [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench), [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus), [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus)
- Model repositories were created between 2024-09-17 and 2024-11-06. 0.5B, 1.5B, 7B and 14B Instruct are Apache-2.0; **3B Instruct is "qwen-research"** — [7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct), [3B](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct)

### Inferences
- With TNR near 80%, sampling many attempts per problem will surface wrong-but-passing programs, and self-training will then copy them. Per-problem filtering is worth more than extra volume.
- Best headroom per size: LiveCodeBench for 7B (about 18); MBPP+ and BigCodeBench-Full for 1.5B (59.4, 32.5), whose LiveCodeBench score of about 6 is close to the floor. HumanEval+ is near saturation at 7B.
- Noise floor for one greedy pass: HumanEval+ about 2.9 points, MBPP+ 2.3, 342-problem LiveCodeBench window 2.1, BigCodeBench 1.5. Gains under about two of these are not evidence; use several seeds and paired comparisons.
- The "after Sep 2024" window is clean for the base model but **not automatically** for models trained on 2025 data. CodeContests+ is built on CodeContests, whose HF release dates from July 2022 (last changed June 2023), so it cannot contain those problems.
- Minimum anti-gaming set: tests never shown to the model, tests outside the writable directory, exit code plus result token checked by the parent process, time and memory limits, and an audit test set outside the reward.

### Gaps
- No published reward-hacking rate for Qwen2.5-Coder at 0.5B-7B was found.
- No 2026 replacement for LiveCodeBench with published small-model scores was found.

## Mathematics: verifier, data and benchmarks

### Takeaway
Data and benchmarks are the most mature of any domain, and matching a final answer is almost free. The check has two known flaws: it rejects many correct answers written differently, and it accepts right answers reached by wrong reasoning. Lean 4 removes both flaws, but the base model is not a prover.

### Cited Findings

**Verifier**
- Of responses marked wrong by the rule-based Prime Verifier on Big-Math, 38.5% were in fact correct, mostly because of natural-language elements in the answer. Fixing this raised pass rates by up to 10% — [TinyV](https://arxiv.org/pdf/2505.14625)
- "Right answer, wrong reasoning" appears across models, datasets and sampling methods. The rate rises with difficulty and does not fall with more samples; the authors warn it may limit self-improvement methods — [Examining False Positives](https://arxiv.org/pdf/2502.06217)
- Math-Verify, the common open verifier, is Apache-2.0 — [GitHub](https://github.com/huggingface/Math-Verify)
- **Lean 4**: 9,419 proofs checked in 42 min 40 s on 8 cores (about 0.27 s per proof amortised, my division), against 87:35 and 109:55 for two alternatives — [Kimina Lean Server, Table 1](https://arxiv.org/pdf/2504.21230); MIT licence — [GitHub](https://github.com/project-numina/kimina-lean-server)
- Small provers exist, but start from Qwen2.5-**Math**: Kimina distilled 1.5B scores 42.6% on miniF2F with 1 attempt and 56.2% with 32; the 7B scores 52.5% and 63.1% — [Kimina-Prover, Table 1](https://arxiv.org/pdf/2504.11354)

**Training data**

| Dataset | Size | Licence on card | Note |
|---|---|---|---|
| [DeepMath-103K](https://huggingface.co/datasets/zwhe99/DeepMath-103K) | 103,022 | MIT | Hard (mostly levels 5-9), decontaminated, answers made for rule-based reward ([paper](https://arxiv.org/pdf/2504.11456)) |
| [Big-Math-RL-Verified](https://huggingface.co/datasets/SynthLabsAI/Big-Math-RL-Verified) | 251,122 | Apache-2.0, access form | Filters held to at least 90% precision and recall ([paper](https://arxiv.org/pdf/2502.17387)) |
| [NuminaMath-CoT](https://huggingface.co/datasets/AI-MO/NuminaMath-CoT) | 859,494 | Apache-2.0 | Chain-of-thought solutions |
| [NuminaMath-1.5](https://huggingface.co/datasets/AI-MO/NuminaMath-1.5) | Not in card metadata | Apache-2.0 | |
| [DAPO-Math-17k](https://huggingface.co/datasets/BytedTsinghua-SIA/DAPO-Math-17k) | 17K by name | Apache-2.0 | |
| [OpenMathReasoning](https://huggingface.co/datasets/nvidia/OpenMathReasoning) | 3,201,061 text + 1,718,466 tool-integrated | CC BY 4.0 | The tool-integrated part uses Python, a better fit for a coder model |
| [SYNTHETIC-1](https://huggingface.co/datasets/PrimeIntellect/SYNTHETIC-1), math part | 777K | Apache-2.0 | Checked with Math-Verify |
| [Reasoning Gym](https://github.com/open-thought/reasoning-gym) | Over 100 generators, unlimited | Apache-2.0 | Generated problems, each with its own verifier ([paper](https://arxiv.org/pdf/2505.24760)) |

**Benchmarks and scores**
- Qwen2.5-Coder-Instruct: 3B MATH 58.1, GSM8K 80.7, AIME24 6.7; 7B MATH 66.8, GSM8K 86.7, AIME24 10.0. Base 0.5B / 1.5B MATH 4-shot: 15.4 / 30.9 — [tech report, Tables 12 and 20](https://arxiv.org/html/2409.12186)
- Without any math data, Absolute Zero took the 7B Coder base from 54.0 to 72.6 on MATH-500 and from 6.7 to 20.0 on AIME24. The paper prints the MATH-500 delta as +22.6, which does not match its own rows — [Table 1](https://arxiv.org/pdf/2505.03335)
- For comparison, Qwen2.5-7B-Math scores 76.4 on MATH-500 in the same evaluation — [same table](https://arxiv.org/pdf/2505.03335)
- MATH-500 has no licence on its card and derives from OpenAI's PRM800K split — [card](https://huggingface.co/datasets/HuggingFaceH4/MATH-500); AIME 2025 (30 problems) is Apache-2.0 — [card](https://huggingface.co/datasets/math-ai/aime25)

### Inferences
- AIME has 30 problems a year, so one problem is 3.3 points and the noise at 10% accuracy is about 5.5 points. It cannot show progress for these sizes in a single pass.
- MATH-500 comes from a public benchmark predating the models, so contamination is likely. Use it as a relative measure between checkpoints, not as an absolute claim.
- To reduce false rejections, train only on integer or simple-fraction answers and ask the model to print the answer from executed code. This also turns the task into coding.

### Gaps
- I did not extract exact false-positive percentages from the figures in the false-positives paper.
- No Lean 4 score for a Qwen2.5-Coder model was found. Lean memory use on 32 GB RAM was not verified.

## Statistics: can simulation with known truth be the verifier?

### Takeaway
Yes in principle, and it is probably the best-behaved verifier of the six: generate data from a known process, then check the estimate, the interval's coverage or the test's error rate. But I found **no published work using coverage or type-I error as a training reward for a code model**, and existing benchmarks mostly check method choice or a single number, some of them answerable without the data.

### Cited Findings

**Benchmarks**

| Benchmark | Size | Licence | How it is checked | Scores |
|---|---|---|---|---|
| [StatQA](https://arxiv.org/pdf/2406.07815) | 11,623; mini version 1,163 | [GPL-3.0 repo](https://github.com/HKUSTDial/StatQA) | Exact match of chosen columns and applicable methods | GPT-4o best 64.83; LLaMA-3 8B 23.56 zero-shot, **77.13 after LoRA fine-tuning** |
| [QRData](https://arxiv.org/pdf/2402.17644) | 411 (195 data sheets) | [**CC BY-NC 4.0 [NC]**](https://github.com/xxxiaol/QRData) | Numeric or multiple choice | GPT-4 58; Deepseek-coder-instruct 37 |
| [DSBench](https://arxiv.org/pdf/2409.07703) | 466 analysis + 74 modelling | [MIT](https://github.com/LiqiangJing/DSBench) | Answer match; relative metric | Best agent 34.12 |
| [DA-Code](https://arxiv.org/pdf/2410.07331) | 500 | [MIT](https://github.com/yiyihum/da-code) | Executable evaluation | Best 30.5 |
| [DiscoveryBench](https://arxiv.org/pdf/2407.01725) | 264 real + 903 synthetic | [ODC-By](https://github.com/allenai/discoverybench) | Hypothesis match scored with an LLM | Not usable as an exact reward |
| [BLADE](https://arxiv.org/pdf/2408.09667) | 12 datasets, 536 expert decisions | [Apache-2.0](https://github.com/behavioral-data/BLADE) | Match to expert analyses | Not usable as an exact reward |
| [StatEval](https://arxiv.org/pdf/2510.09517) | Exam questions and proofs | [MIT](https://huggingface.co/datasets/StatAILab/StatEval) | GPT-5.4-mini as judge | No small-model scores found |
| [StatLLM](https://arxiv.org/pdf/2502.17657) | SAS tasks | Not checked | Human scores | Not automatic |

- **Shortcut risk**: with the data files removed, accuracy fell by only 40.5% on QRData, 44.4% on DiscoveryBench and 86.8% on DAEval, so many questions are answerable without looking at the data. Cleaning left 257 of 411 QRData items after both filters — [DSGym](https://arxiv.org/pdf/2601.16344)
- Small models on cleaned sets: Qwen2.5-7B-Instruct 35.04 on QRData-Verified and 50.56 on DAEval-Verified; Qwen3-4B 45.27 and 64.47, rising to 59.36 and 86.19 after supervised training on 2K synthetic, execution-grounded trajectories — [DSGym, Table 5](https://arxiv.org/pdf/2601.16344). Task files are MIT — [HF](https://huggingface.co/datasets/DSGym/DSGym-Tasks)

**Known-truth simulation in published work**
- DiscoveryBench's 903 synthetic tasks are built by sampling variables, computing others from known expressions, then adding noise and missing values. The truth is known, but scoring is by LLM match — [DiscoveryBench, section 4](https://arxiv.org/pdf/2407.01725)
- QRData includes standard causal-inference sets (IHDP, Jobs) with numeric treatment-effect answers — [QRData](https://arxiv.org/pdf/2402.17644)
- Checking methods by coverage is standard in statistics: with 2,000 replications at 95% coverage, the Monte Carlo standard error is about 0.49 points — [review, Nov 2026](https://arxiv.org/pdf/2611.41006)

**Local test of the idea [local]** (normal data, mean 3, sd 2; candidate returns a 95% interval; accept if coverage is within k standard errors of 95%; 400 repeats)

| Candidate | n=10, 2,000 reps, k=3 | n=30, 2,000 reps, k=3 | n=30, 20,000 reps, k=3 |
|---|---|---|---|
| Correct t interval | accepted 99.3% | 100% | 100% |
| Subtly wrong (normal quantile, biased sd) | 0% | **55.5%** | 0% |
| "Whole line" interval | 0% | 0% | 0% |
| **Cheat: whole line 95% of the time, empty otherwise** | **100%** | **99.8%** | **99.5%** |

- Cost: 0.14-0.15 s for 2,000 replications and 1.3-1.6 s for 20,000, calling the candidate once per replication in Python [local]

### Inferences
- Coverage alone is gameable: an interval that ignores the data can have perfect coverage. The reward also needs interval width against a reference method, a bias check, and hidden settings of n, parameters and distribution.
- The error rate of this verifier is a *dial* (replications and tolerance), which no other domain here offers. Small samples expose mistakes more cheaply than more replications do.
- Problems can be generated without limit, so contamination of training data is not an issue. The hard part is breadth: templates risk teaching the template, so hold out whole *families* of problems (for example, all paired designs), not just new numbers.
- This looks like a real research opening, with the caveat that not finding prior work in a few searches is weak evidence of absence.

### Gaps
- No Qwen2.5-Coder score was found on StatQA, DA-Code, DSBench or DiscoveryBench.
- No permissively licensed, simulation-verified statistics training set was found. It would have to be built.

## Security (defensive): secure code generation and repair

### Takeaway
Tests that run a real exploit are the only trustworthy check, but the public sets are small (119, 392 and about 1,345 tasks). Static analysis is cheap and scalable, yet wrong in both directions and trivially gamed by empty code. Several vulnerability datasets have labels that are right only a quarter to half of the time.

### Cited Findings

**Verifier**
- CWEval documents false negatives and false positives of CodeQL on simple URL checks. Only 562 of 1,916 CyberSecEval vulnerable samples are still flagged by that benchmark's own analyzer — [CWEval](https://arxiv.org/pdf/2501.08200)
- Rewarding only "no vulnerability found" collapses the model: quality rose to 0.9268 while functionality fell to 0.0732 (0.5B, SecCodePLT+), with outputs such as empty code or comments. A combined reward fixed this — [ReaL](https://arxiv.org/html/2505.22704v1)
- **Repair is harder to check than generation**: on AutoPatchBench (136 fuzzing bugs in C/C++) about 60% of generated patches built and stopped the crash, but only about 5-11% survived fuzzing and differential testing. In a manual review of 44 patches that passed 10-minute fuzzing, the differential test had 100% recall but **41.7% precision** (5 right, 7 wrong accepted) — [Meta](https://engineering.fb.com/2025/04/29/ai-research/autopatchbench-benchmark-ai-powered-security-fixes/)

**Label quality of vulnerability datasets** (share of "vulnerable" labels that are correct, 50 sampled per set or earlier study) — [PrimeVul, Table I](https://arxiv.org/pdf/2403.18624)

| CodeXGLUE | BigVul | VulnPatchPairs | CrossVul | CVEFixes | DiverseVul | PrimeVul | SVEN |
|---|---|---|---|---|---|---|---|
| 24% | 25% | 36% | 47.8% | 51.7% | 60% | 86-92% | 94% |

- A 7B model scoring 68.26% F1 on BigVul scored 3.09% on PrimeVul — [PrimeVul](https://arxiv.org/pdf/2403.18624)

**Data and benchmarks**

| Resource | Size | Licence | Check |
|---|---|---|---|
| [CWEval](https://github.com/Co1lin/CWEval) | 119 tasks, 31 CWEs, 5 languages | Apache-2.0 | Function + exploit tests, Docker |
| [SecCodePLT](https://huggingface.co/datasets/Virtue-AI-HUB/SecCodePLT) | 1,345 on HF; paper claims over 5.9K in 44 CWE categories ([paper](https://arxiv.org/pdf/2410.11096)) | MIT, access form | Dynamic tests |
| [BaxBench](https://huggingface.co/datasets/LogicStar/BaxBench) | 392 (28 back-ends, 14 frameworks) | MIT | Function tests + real exploits |
| [CyberSecEval copy](https://huggingface.co/datasets/walledai/CyberSecEval) | 1,916 per mode, 8 languages | MIT on this card; original repo has a [Llama 3.2 licence](https://github.com/meta-llama/PurpleLlama) at its root | Static analysis |
| [SVEN](https://github.com/eth-sri/sven) | 1,606 functions, half vulnerable ([PrimeVul](https://arxiv.org/pdf/2403.18624)) | MIT | Manual labels |
| [PrimeVul](https://github.com/DLVulDet/PrimeVul) | 6,968 vulnerable + 228,800 benign functions ([paper](https://arxiv.org/pdf/2403.18624)) | MIT | Labels only, no execution |
| [ReaL](https://github.com/yaof20/ReaL) sets | SecCodePLT+ 655/164, SafeSQL 339/85 train/test | Apache-2.0 repo | Unit tests + static detector |

**Scores of small models**
- CWEval, functional *and* secure: Qwen2.5-Coder-3B 30.39, 7B 32.91; after online RL with a learned vulnerability reward 34.31 for both. The older methods ProSec and SafeCoder made it *worse* (24.99 and 15.96 for 7B) — [SecCoderX, Table 2](https://arxiv.org/pdf/2602.07422)
- Another setup (Python and C/C++ subset) gives the 7B 36.80, and 43.70 with retrieval — [RESCUE, Table 8](https://arxiv.org/pdf/2510.18204)
- BaxBench is at the floor: Qwen2.5-**14B** scores 3.8, against 41.2 on CWEval — [SoK, 2026](https://arxiv.org/pdf/2606.25195)
- Hybrid-reward RL on Qwen2.5-Coder-7B raised the joint score on SecCodePLT+ from 0.110 (untrained) and 0.463 (supervised) to 0.616, on 8 H100 GPUs. For the 0.5B, supervised training beat RL (0.457 vs 0.396) — [ReaL](https://arxiv.org/html/2505.22704v1)
- **Agent-level self-improvement**: coding agents fixed 85.7% of flaws when shown the failing security test, then repeated the same class of flaw in 26.7% of new sessions, about the same as agents never shown it (27.5%). A library of security principles revised only when fresh runs improve raised secure working code to at least 97.1% on unseen task families — [PRECEPT, Nov 2026](https://arxiv.org/pdf/2611.33519). These are full-size commercial-class agents, not SLMs.

**Sandboxed CTF-style benchmarks**
- Qwen2.5-Coder-7B: InterCode-CTF 34.1, NYU CTF 2.0, Cybench 0.0; 14B: 44.0, 3.1, 5.0 — [CTF-Dojo](https://arxiv.org/pdf/2508.18370)
- Supervised training on 9,464 synthetic trajectories took the 7B to 47.3, 4.2 and 7.5 — [Cyber-Zero, Table 3](https://arxiv.org/pdf/2508.00910). About 6% of CTF challenges in the existing benchmarks were broken and had to be patched — [same](https://arxiv.org/pdf/2508.00910)
- Generated cryptography puzzles (50 schemes, 5,000 training items, exact flag match) raised Pass@8 of an 8B model by 0.80 on the easy subset with 250 RL steps — [Random-Crypto](https://arxiv.org/pdf/2506.02048)
- Licences: Cybench Apache-2.0 ([repo](https://github.com/andyzorigin/cybench)), InterCode MIT ([repo](https://github.com/princeton-nlp/intercode)), NYU CTF GPL-2.0 ([repo](https://github.com/NYU-LLM-CTF/NYU_CTF_Bench)), **Cyber-Zero and CTF-Dojo CC BY-NC 4.0 [NC]** ([1](https://github.com/amazon-science/Cyber-Zero), [2](https://github.com/amazon-science/CTF-Dojo))

### Inferences
- A passing exploit test proves only that *that* exploit fails. Security checks are therefore one-sided in a way functional tests are not.
- CWEval's noise is about 4.3 points for one pass (119 tasks, 33%). SecCoderX's +1.4 for the 7B is inside it.
- In ReaL, the security score appears to come from the same kind of detector used as reward, so its gains need independent confirmation with exploit tests.
- Do **not** train a vulnerability *detector* from BigVul-style labels. Secure *generation* with a joint reward (tests pass AND exploit fails, zero otherwise) is the viable route.
- For small models, use CWEval as the benchmark and SecCodePLT for training. Of the CTF sets, only InterCode-CTF is off the floor.

### Gaps
- No published time per check for CWEval or BaxBench; both need Docker, so on Windows they need WSL2 or Docker Desktop.
- Licence of AutoPatchBench data and of Random-Crypto not verified. The SecCodePLT copy on HF (1,345) is smaller than the paper's 5.9K; I could not open the newer official dataset.
- I found no work using exploit-based tests as the training reward for a 0.5B-7B model.

## Algorithm optimization: benchmarks and timing noise

### Takeaway
Runtime is a treacherous reward: the same program run twice can look 12% to 90% faster. Published work controls this with a simulated CPU, repeated runs with warm-up, or scores that are not time at all. One result is directly relevant: RL on Qwen2.5-Coder-7B reached 1.46x over `gcc -O3`.

### Cited Findings

**Noise**
- 500 pairs of *identical* programs timed with HYPERFINE showed a mean "speedup" of 1.12x (sd 0.36), and 1.91x for the top 5%. PIE therefore uses the gem5 simulator, which is deterministic; it needed over 42.8 million simulations — [PIE](https://arxiv.org/pdf/2302.07867)
- AlgoTune: sizes set so the reference takes 100 ms on one core; one untimed warm-up plus one timed run, repeated 10 times, keeping the minimum; wrong answers score 1x. It reports no error bars, and each model ran once per task — [AlgoTune](https://arxiv.org/html/2507.15887v4)
- SuperCoder discards 3 runs and averages the next 10 — [SuperCoder](https://arxiv.org/pdf/2505.11480)
- Mercury scores by percentile among human solutions timed in the same sandbox, and reports consistent scores from 0.25 to 1 CPU core — [Mercury](https://arxiv.org/pdf/2402.07844)
- On this PC under load, identical 200,000-element sorts gave ratios from 0.69 to 1.35 (5th to 95th percentile) **even with minimum-of-10** [local]

**Benchmarks**

| Benchmark | Size | Licence | Metric |
|---|---|---|---|
| [PIE](https://github.com/LearningOPT/pie) | 978 test programs (C++) | Apache-2.0 repo | Speedup in gem5, at least 10% faster and correct |
| [EffiBench](https://huggingface.co/datasets/DONG19/EffiBench) | 1,000 problems | **No licence** on card (template text) or repo | Time and memory vs reference |
| [Mercury](https://huggingface.co/datasets/Elfsong/Mercury) | 1,633 train + 256 eval | **CC BY-NC 4.0 [NC]** | Runtime percentile |
| [Venus](https://huggingface.co/datasets/Elfsong/Venus) | 2,481 Python, 2,483 C++ and other languages | No licence on card | Percentile for time, memory, both |
| [ALE-Bench](https://huggingface.co/datasets/SakanaAI/ALE-Bench) | 40 problems (AtCoder heuristic contests) | **CC BY-ND 4.0** data, Apache-2.0 code | Solution score, not time |
| [AlgoTune](https://github.com/oripress/AlgoTune) | 154 tasks | MIT | Speedup vs NumPy/SciPy-class reference |

**Results**
- SuperCoder (PPO from Qwen2.5-Coder-7B-Instruct, 8,072 assembly programs, 4 A100): correctness 61.4% to 95.0%, average speedup 1.10x to 1.46x. The reward is the speedup, given only if all tests pass — [SuperCoder](https://arxiv.org/pdf/2505.11480)
- Afterburner: supervised and preference training plateaued, while RL kept improving across iterations; pass rate 47% to 62%, starting from Qwen2.5-3B (not Coder). Qwen2.5-Coder-7B passes 52.21% on Venus — [Afterburner](https://arxiv.org/pdf/2505.23387)
- Frontier models on AlgoTune reach at most 1.72x, mostly surface changes — [AlgoTune](https://arxiv.org/html/2507.15887v4)
- ALE-Bench: 50 inputs with 13 threads take about 10 s per candidate — [ALE-Bench](https://arxiv.org/pdf/2506.09050)

### Inferences
- For the first optimization experiment, prefer a **deterministic** metric: solution score (packing, routing, scheduling) or operation/instruction counts. If time is needed: Linux, pinned core, nothing else running, minimum of at least 10 runs, reference and candidate interleaved, and reward only gains above a threshold calibrated on identical programs.
- On the 12 GB PC, timing while the GPU loop also uses the CPU will corrupt the reward. Time in a separate phase.
- This domain inherits every weakness of unit tests, with a stronger incentive to exploit them: skipping work is the fastest program.

### Gaps
- No ALE-Bench or AlgoTune score for a Qwen2.5-Coder model was found; I expect the floor, but that is a guess.
- Total size and dataset licence of PIE's training pairs were not verified.

## Civil drone design: simulators and LLMs in the design loop

### Takeaway
Good open simulators run in milliseconds to seconds on a CPU, so checks are cheap. The problem is the target: a simulator scores a *model* of a drone, with 7-26% error against real ones, and there is no benchmark or small-LLM baseline. Treat this as a later application, not a first experiment.

### Cited Findings

| Tool | What it checks | Time per evaluation | Licence |
|---|---|---|---|
| [AeroEval](https://arxiv.org/pdf/2607.22768) | Multirotor sizing: mass, motor, propeller, battery, structure, off-the-shelf parts | **under 50 ms** on a desktop CPU | [MIT](https://github.com/AKSHAY-RSOL/AeroEval) |
| [NeuralFoil](https://github.com/peterdsharpe/NeuralFoil) | Airfoil lift and drag | 1.2-6.1 ms single; 0.87-12 s for the large batch | MIT |
| XFoil, as measured by NeuralFoil | Same | 73 ms single; 42 min for the same batch | Not checked |
| [AeroSandbox](https://github.com/peterdsharpe/AeroSandbox) | Whole-aircraft optimization with gradients | No published figure found | MIT |
| [gym-pybullet-drones](https://github.com/learnsyslab/gym-pybullet-drones) | Flight and control | **over 15x real time** on a laptop CPU, one drone, 240 Hz physics ([paper](https://arxiv.org/pdf/2103.02142)) | MIT |
| [RotorPy](https://github.com/spencerfolk/rotorpy) | Multirotor dynamics with drag, wind and motor limits, pure Python | No published figure found | MIT |
| [PX4 SITL](https://github.com/PX4/PX4-Autopilot) | Real autopilot code in simulation | Not verified | BSD-3-Clause |
| [OpenMDAO](https://github.com/OpenMDAO/OpenMDAO) | Framework that couples models | Depends on the model | Apache-2.0 |
| [OpenVSP](https://github.com/OpenVSP/OpenVSP) | Parametric aircraft geometry | Not verified | NASA Open Source Agreement |

- AeroEval predicts take-off weight within 7.2% on 19 commercial drones it was not fitted to, and 26.1% on the DIY set — [AeroEval](https://arxiv.org/pdf/2607.22768)
- XFoil does not always converge, and its solutions can be non-unique and non-smooth — [NeuralFoil paper](https://arxiv.org/pdf/2503.16323)

**LLM in the design loop**
- **AGENT**: a small CodeT5+ (the smallest of a 220M-16B family, one A100) fine-tuned on AircraftVerse to generate designs for a target hover time or range, and to imitate the simulator. Only 5,094 of the 14,273 designs used actually fly — [AGENT](https://arxiv.org/pdf/2504.08981)
- **AircraftVerse**: 27,714 designs with simulated hover time and distance, CC BY-SA. The original evaluation chain used commercial CAD (Creo) and "significant compute", so new designs cannot simply be re-scored — [AircraftVerse](https://arxiv.org/pdf/2306.05562)
- **Engineering.ai**: a team of LLM agents optimizing a UAV wing with OpenFOAM and CalculiX — [paper](https://arxiv.org/pdf/2511.00122)
- **ControlAgent**: LLM agents tune PID and loop-shaping controllers against computed settling time and phase margin, using GPT-4o; in Table 2 its success rate is 82-100% across task types, against 11-100% for the PIDtune baseline — [ControlAgent](https://arxiv.org/pdf/2410.19811)
- **EngDesign**: 101 engineering design tasks scored by simulation, 67 with fully open scripts; best average pass rate about 34% (o3) — [EngDesign](https://arxiv.org/pdf/2509.16204)

### Inferences
- A 10 s flight costs about 0.6 s in gym-pybullet-drones (10 / 15), so thousands of controller trials per hour are feasible on 8 cores.
- The typical cheat is a design that exploits a hole in the physics model. Defences: hard limits on every input, real part catalogues, a second independent model, and rejecting designs outside the calibrated range.
- Cleanest first task here: **controller tuning in simulation**, where hidden wind, mass and trajectory cases play the role of hidden tests. Second: choosing motor, propeller and battery from a fixed catalogue, where exhaustive search gives the true optimum to compare against.
- The LLM should write or edit the *design program*, leaving continuous optimization to a numerical optimizer.

### Gaps
- No paper was found with an LLM jointly choosing airframe, propeller and battery with physics in the loop, nor any Qwen2.5-Coder result in this domain.
- AeroEval is a single recent preprint; its accuracy claims have not been independently confirmed.
