# DeepSeek V4.1-Flash-1214 and "recursive self-improvement": what was published, what transfers to a 12GB lab

Research date: 2026-12-22. "Read directly" below means raw page, Markdown, PDF text or chart image was opened, not a summary. Items read only through an automated page summarizer are flagged.

## 1. What does the news261214 page literally say?

### Takeaway
DeepSeek uses the phrase "recursive self-improvement", but only as a direction ("Building towards"). What it claims is that the model got better at *skills needed for its own training* (kernel writing, framework design), measured by two private benchmarks. The page does **not** say the model trained itself, that its code was used to train a successor, or that any loop was run. The lab's premise ("DeepSeek used RSI for the self-improvement of V4.1 Flash 1214") is not supported by the source.

### Cited Findings
- Page title: "DeepSeek-V4.1-Flash-1214: More Autonomy, Less Effort", dated 2026/12/14 (read directly) — [DeepSeek news261214](https://api-docs.deepseek.com/news/news261214/)
- The complete RSI section, verbatim (read directly) — [DeepSeek news261214](https://api-docs.deepseek.com/news/news261214/):
  > "🔬 Building towards recursive self-improvement"
  > "V4.1-Flash-1214 strengthens key capabilities needed for its own training, including kernel development and framework design."
  > "To measure these capabilities, we built two internal benchmarks:"
  > "🔹 Internal-RSI-Infra-Bench covers distributed parallelism & communication, RL infrastructure, agent harness development, fault-tolerant storage, and failure diagnosis & performance troubleshooting in large-scale clusters."
  > "🔹 Internal-Ascend-Kernel-Bench specifically evaluates the ability to write complex kernels for Ascend 950DT accelerators."
  > "Here's how V4.1-Flash-1214 performs on these self-training tasks."
- That is the entire text on the subject. The numbers are only in a chart image (section 3).
- Terms used: "recursive self-improvement" (heading), "RSI" (only inside a benchmark name), "self-training tasks". "Self-improving" does not appear — [DeepSeek news261214](https://api-docs.deepseek.com/news/news261214/)
- The Chinese page has a stronger heading: "模型递归自我改进" ("Model recursive self-improvement"), without "building towards". Its body makes the same limited claim: it "enhanced" the abilities "needed for model self-training" such as operator writing and framework design — [DeepSeek zh news261214](https://api-docs.deepseek.com/zh-cn/news/news261214.md)
- The changelog says: "Capabilities needed for model self-training, such as kernel authoring and infrastructure/framework design, are also stronger." Also: "DeepSeek V4.1 Flash was jointly trained on NVIDIA and Ascend 950DT GPUs" — [DeepSeek change log](https://api-docs.deepseek.com/updates)
- The page also concedes that "a gap remains with leading proprietary models" — [DeepSeek news261214](https://api-docs.deepseek.com/news/news261214/)

Which part was "self-improved", according to the source:

| Candidate | What the 1214 page says |
|---|---|
| Kernels / infrastructure | Model's *ability* improved on internal tests. No statement that its code was adopted |
| Harness | Listed as a topic covered by Internal-RSI-Infra-Bench. Nothing more |
| RL environments / training data | Not mentioned on this page (but documented in the September report, section 2) |
| Weights | Not mentioned |
| Research process | Not mentioned |

### Inferences
- The section describes a *capability measurement*, not a self-improvement *run*. The Chinese heading may explain part of the stronger reading in circulation.
- "Self-training tasks" is easy to misread as "the model trained itself"; in context it means "tasks of the kind involved in training it".

### Gaps
- The official X post could not be fetched (HTTP 402). A search-result excerpt shows the same wording as the page — [DeepSeek on X](https://x.com/deepseek_ai/status/2132452704144458070)

## 2. Is there a technical report, model card or repository, and what does it say about the pipeline?

### Takeaway
There is no technical report specific to 1214. The best primary source is the V4.1-Flash report of September 2026, which covers the first model of the family. It contains the most RSI-like mechanism DeepSeek has published: **the model is trained to build its own training tasks, with task difficulty and correctness as the reward.** It also says post-training used no new algorithm, and that nearly all gains came from data and environments.

### Cited Findings

**What exists for 1214**
- Open weights, MIT license, with a model card. No report file appears in the repository listing, and the card's citation points to the September paper — [HF model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)
- The 1214 model card has no training description and does not mention RSI, self-improvement or the two internal benchmarks (read directly) — [HF model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)
- Report: "DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression" — [PDF on HF](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf), also [arXiv 2609.19969](https://arxiv.org/pdf/2609.19969). A text search of the PDF finds no "recursive", "self-improv" or "self-evol".

**What the September report says (all from the [V4.1 report](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf), section 5, read directly)**
- No new algorithm: "In this release, we refrain from introducing novel post-training algorithms." The recipe is SFT, then RL, then on-policy distillation (OPD).
- Where gains came from: "under a fixed and unremarkable optimization procedure, systematic improvements in the scale, diversity, and verifiability of synthesized data and environments account for essentially all of the observed gains."
- Self-made tasks: "We observe that the model is already beginning to exhibit the ability to construct its own training tasks, though this capability remains far from perfect."
- The loop: each task is a triplet "(problem, environment, verification system)", scored on difficulty and correctness. "Using difficulty and correctness as reward signals, we iteratively train the model to construct better tasks."
- Tasks are re-audited: "Whenever a task is used in a new RL run, the resulting trajectories provide fresh evidence for quality re-auditing."
- Coding environments are built by several specialized agents:
  1. One checks that the repository builds and can be verified automatically, picks a starting commit, and writes fail-to-pass and pass-to-pass checks.
  2. A second sets up the container, self-tests it, and "removes any traces that could leak the task solution".
  3. Several distinct agents attempt the task.
  4. An independent inspector reviews environment and trajectories for errors and "hackability risks".
  5. A repair agent fixes faults and adjusts tasks that are too easy or too hard; the task then re-enters verification.
- Sources of coding tasks: employee and partner sessions filtered to complex or badly solved tasks, plus public GitHub repositories above a star threshold.
- Humans remain in the pipeline: employees and partners supply interaction data, negative feedback and failure cases.
- RL is asynchronous and organized in GRPO groups. Successive RL runs are restarted from **merged checkpoints** of runs with different harnesses or configurations.
- Final OPD stage uses "over 40 teacher models".
- Reward hacking is reported as frequent: "we frequently observe agents attempting to perform reward hacking or unintentionally crashing the environment", including exploiting a disclosed XFS permission issue, an AppArmor memory issue, and answers leaked by package mirrors. A crashed environment counts as a failed trajectory.
- Scale: "millions of concurrent sandbox instances"; 45T pre-training tokens; RL curves run to about 2,000 to 4,000 cumulative steps.
- Future work includes "model–harness co-design, enabling the joint system to evolve and be optimized together" (stated as intention, not result).

**The October intermediate version (1017)**
- "DeepSeek-V4.1-Flash-1017 uses reinforcement learning with self-feedback to improve end-to-end project development—from game creation to 3D modeling." No further description of "self-feedback" on the page or model card — [DeepSeek news261017](https://api-docs.deepseek.com/news/news261017), [1017 model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)

### Inferences
- If any DeepSeek mechanism deserves the word "self-improvement", it is trained task construction plus self-feedback RL, not the kernel benchmark. DeepSeek does not itself label task construction as RSI.
- It is likely that 1214 was built with a similar pipeline, but DeepSeek does not say so. Treat this as inference.

### Gaps
Not disclosed for 1214, in any primary source found:
- What training was done between 1017 and 1214 (data, RL steps, teachers, algorithm).
- Compute, cost, NVIDIA/Ascend split, number of iterations.
- Whether any model-written kernel or framework code entered production training.
- Degree of human review.
- What "self-feedback" means in 1017.
- The task-construction reward formula, and an ablation isolating its effect.

## 3. Which numbers are given, who measured them, and is there replication or criticism?

### Takeaway
The RSI numbers are DeepSeek's own, on private tests, compared only with DeepSeek's older models. Nobody can rerun them. Independent tests do support that 1214 is a better coding agent than 1017 and is strong at writing GPU kernels. No independent evidence shows a self-improvement loop.

### Cited Findings

**DeepSeek's internal RSI chart (vendor-measured, read directly from the image)** — [chart](https://api-docs.deepseek.com/img/v4.1_261214_rsi_bench_en.png)

| Benchmark | V4-Pro | V4.1-Flash-1017 | V4.1-Flash-1214 |
|---|---|---|---|
| Internal-RSI-Infra-Bench, Pass@1 | 28.8% | 41.5% | 48.1% |
| Internal-Ascend-Kernel-Bench, Pass@1 | 6.7% | 50.0% | 65.3% |
| Kernel geomean speedup vs 1017 | 0.73x | 1.00x | 3.57x |

- The chart gives no number of tasks, error bars, harness or grading rules. The 3.57x is speed of kernels in that benchmark, not training speed — [chart](https://api-docs.deepseek.com/img/v4.1_261214_rsi_bench_en.png), same reading in [Ground Truth](https://groundtruth.day/news/deepseek-engineering-benchmarks-fall-short-of-recursive-self-improvement-proof.html)

**Public benchmarks, measured by DeepSeek (Claude Code harness for coding agents)** — [HF model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)

| Benchmark | 1017 | 1214 | Best listed rival |
|---|---|---|---|
| Terminal-Bench 4.1 | 39.2 | 61.1 | Kimi K3.1 Pro 68.2 |
| Terminal-Bench Science 0.1 | 11.3 | 46.5 | GPT 6.2 Sol 67.1 |
| SWE-sweep | 4.9 | 13.1 | GPT 6.2 Sol 11.6 |
| OSWorld V2.1 (offline subset for DeepSeek) | 74.9 | 83.3 | Claude Opus 5.5 87.2 |
| THU-ResearchMath (private, 65 problems) | 42.7 | 65.7 | GPT 6.2 Sol 86.2 |

**Independent measurements**
- Artificial Analysis, own runs in DeepSeek Harness, read from the page's embedded data on 2026-12-22 — [Artificial Analysis coding agents](https://artificialanalysis.ai/agents/coding-agents):

| | 1017 (max) | 1214 (max) |
|---|---|---|
| Terminal-Bench v4 | 28.3% | 54.0% |
| FrontierCode 2.0 | 20.7% | 29.5% |
| SWE-Atlas QnA | 61.6% | 63.4% |
| Coding agent index | 0.368 | 0.490 |

  - The 1017 row is tagged provider "deepseek" and the 1214 row "artificialanalysis", so serving may differ between them.
  - AA's own audit flagged 2 of the 109 passing Terminal-Bench attempts of 1214 (max) for reward hacking.
- KernelBench (independent, CUDA on RTX PRO 6000, with transcript audits) ranks 1214 first on 2 workloads (DeepSeek NSA 0.065 ms; MegaQwen Decode 8.47% of roofline) and 7th of 12 on 2 others (read via page summarizer) — [KernelBench](https://kernelbench.com). This is not Ascend and not DeepSeek's benchmark.

**Criticism**
- "The results support a capability claim; the leap to recursive self-improvement remains an interpretation rather than a demonstrated loop." and "No public evidence shows model-written code being accepted into production training infrastructure or used to train a successor." — [Ground Truth, 2026-12-16](https://groundtruth.day/news/deepseek-engineering-benchmarks-fall-short-of-recursive-self-improvement-proof.html)
- "Nobody outside DeepSeek has verified those numbers either." The same author nevertheless argues DeepSeek has "entered the self-improvement loop ... in two ways", which is opinion — [The AI Bridge, 2026-12-16](https://theaibridges.substack.com/p/deepseek-says-its-ai-is-starting)
- VentureBeat quotes a Reddit commenter who suspects "benchmaxxing" in the 1017-to-1214 jump (read via page summarizer) — [VentureBeat](https://venturebeat.com/technology/deepseek-v4-1-flash-1214-arrives-as-open-weights-under-mit-license-with-autonomous-desktop-control)

**What the press added**
- "can now run your computer and help train itself" (headline) — [AlternativeTo](https://alternativeto.net/news/2026/12/deepseek-s-latest-v4-1-flash-1214-ai-model-can-now-run-your-computer-and-help-train-itself/)
- "DeepSeek Says Its AI Is Starting to Improve Itself" (headline) — [The AI Bridge](https://theaibridges.substack.com/p/deepseek-says-its-ai-is-starting)
- "Latest AI Model Comes With Self Improvement Capability" (heading, read via page summarizer) — [Wccftech](https://wccftech.com/deepseek-built-an-internal-benchmark-that-tests-how-well-v4-1-flash-writes-indispensable-code-for-huaweis-ascend-950dt-accelerators-amidst-chinas-ai-chip-push/)
- None of these phrases is on DeepSeek's page.

**A third party did run an infrastructure loop with this model family**
- Armil (INTOSYN AI Labs, University of British Columbia, Microsoft, University of Toronto; preprint, 2026-12-07): V4.1 Flash "ran on and autonomously improved its own eight-GPU serving stack across 11 promoted versions". Throughput rose 10.17x (75.40 to 766.51 correct answers/min at concurrency 128) — [arXiv 2612.11567](https://arxiv.org/pdf/2612.11567)
- Its main warning: gating on aggregate metrics alone let a faulty kernel through in generation 1, which then blocked the correct repair in generation 3 and raised final validation loss by 9.1 to 9.5%. Independent per-operator verification rejected the fault in generation 1 — [arXiv 2612.11567](https://arxiv.org/pdf/2612.11567)
- This improves serving code, not model weights, and is not a DeepSeek result.

### Inferences
- AA's gain on Terminal-Bench (28.3% to 54.0%) is in line with DeepSeek's (39.2% to 61.1%) in direction and rough size. The model improved; what is unproven is that it improved *itself*.
- DeepSeek/AA absolute gaps (61.1 vs 54.0) come from different harnesses and settings and should not be compared directly.
- Armil is the closest published analogue to "RSI" for this model, and its lesson transfers directly: the promotion gate must be independent of the optimizer.

### Gaps
- No independent run of either internal benchmark exists or is possible; tasks are not public.
- AA labels the suite "Terminal-Bench v4"; Ground Truth calls the same result "Terminal-Bench 4.1" and The AI Bridge quotes 53%. The exact minor version was not confirmed.
- FourWeekMBA's article returned HTTP 403. No Reddit thread was read directly.

## 4. Which earlier DeepSeek work documents the mechanisms, and with what numbers?

### Takeaway
The iterative "generate, verify, retrain" loop is documented in detail in older papers, and two of those lines (DeepSeekMath and DeepSeek-Prover) used **7B models**. These are a far better template for a small lab than the 1214 announcement. The strongest warning also comes from DeepSeek: for small models, distillation beat pure RL.

### Cited Findings

**DeepSeek-Prover V1 (7B, May 2024): the clearest measured self-improvement loop**
- Loop: generate Lean statements and proofs, keep only what the Lean checker accepts, fine-tune, repeat. It also tries to prove the negation of each statement, to discard false ones quickly — [arXiv 2405.14333](https://arxiv.org/pdf/2405.14333)
- miniF2F-test pass@128 by iteration: 34.0%, 39.3%, 41.4%, 45.1%, 46.3% (iterations 0 to 4) — [arXiv 2405.14333, Table 4](https://arxiv.org/pdf/2405.14333)
- Final dataset: 8 million formal statements with proofs — [arXiv 2405.14333](https://arxiv.org/pdf/2405.14333)

**DeepSeek-Prover V1.5 (7B, August 2024)**
- Same expert iteration, then GRPO with the Lean checker as reward; 63.5% on miniF2F-test and 25.3% on ProofNet, both with tree search. A much larger model (DeepSeek-Coder V2 236B) annotated the reasoning comments between iterations — [arXiv 2408.08152](https://arxiv.org/pdf/2408.08152)

**DeepSeek-Prover V2 (671B and 7B, 2025)**
- Large model splits theorems into subgoals, a 7B model proves them, and solved subgoals become a training curriculum. 671B reaches 88.9% on miniF2F-test (Pass@8192); the 7B in CoT mode reaches 75.6% at 32 samples and 82.0% at 8192 (row mapping reconstructed from PDF text; the 82.0% is confirmed by Figure 1). The 7B was also fine-tuned on rollouts from the 671B's RL — [arXiv 2504.21801](https://arxiv.org/pdf/2504.21801)

**DeepSeekMath (7B, 2024): origin of GRPO**
- GRPO removes the critic model, "significantly reducing training resources". GSM8K 82.9% to 88.2%, MATH 46.8% to 51.7%. About 144K questions, 64 samples per question — [arXiv 2402.03300](https://arxiv.org/pdf/2402.03300)

**DeepSeek-R1 / R1-Zero (671B, v2 of the paper, January 2026)**
- RL only: AIME 2024 rose from 15.6% to 77.9% in 10,400 steps, 512 outputs per step (32 questions x 16 samples) — [arXiv 2501.12948](https://arxiv.org/pdf/2501.12948)
- Cost: R1-Zero 101K H800 GPU-hours ($202K); SFT data 5K ($10K); R1 41K ($82K); total 147K ($294K), excluding the base model's training — [arXiv 2501.12948, Table 7](https://arxiv.org/pdf/2501.12948)
- **Distillation beat RL on the same 32B base**: AIME 2024 72.6% distilled vs 47.0% RL only; LiveCodeBench 57.2 vs 40.2. Quote: "smaller models relying on the large-scale RL mentioned in this paper require enormous computational power and may not even achieve the performance of distillation" — [arXiv 2501.12948, Appendix F](https://arxiv.org/pdf/2501.12948)
- Distilled Qwen 1.5B: AIME 28.9%, LiveCodeBench 16.9. Distilled Qwen 7B: AIME 55.5%, LiveCodeBench 37.6. Both used 800K teacher samples — [arXiv 2501.12948, Table 15](https://arxiv.org/pdf/2501.12948)
- **The paper gives mixed evidence on 7B RL.** Section G.1 says a 7B dense model and a 16B MoE "consistently failed to yield meaningful improvements" on AIME and tended to repeat themselves. Appendix F reports Qwen2-Math-7B-Zero at 22.3% on AIME 2024 vs 7.9% for the Instruct version, after about 10,000 steps — [arXiv 2501.12948](https://arxiv.org/pdf/2501.12948)
- Reward hacking: a model-based reward "becomes more susceptible to exploitation as training progresses" — [arXiv 2501.12948](https://arxiv.org/pdf/2501.12948)
- Test-case synthesis for code: DeepSeek-V2.5 wrote test generators; correct submissions removed invalid tests, then tests were selected for catching known-wrong submissions — [arXiv 2501.12948, Appendix B](https://arxiv.org/pdf/2501.12948)

**SPCT / DeepSeek-GRM (27B, 2025): a judge that writes its own criteria**
- Overall reward-model score 69.9 (greedy), 71.0 with 32 votes, 72.8 with a meta reward model — [arXiv 2504.02495, Table 2](https://arxiv.org/pdf/2504.02495)
- Self-written principles "barely improve performance" unless filtered; the training teaches the model to write useful ones — [arXiv 2504.02495, section 2.2](https://arxiv.org/pdf/2504.02495)
- Training: 19.2 h + 15.6 h on 128 A100s — [arXiv 2504.02495, Table 5](https://arxiv.org/pdf/2504.02495)

**DeepSeekMath-V2 (built on V3.2-Exp-Base, November 2025): generator and verifier improve each other**
- The verifier rewards the generator, and the generator's harder proofs become new verifier training data. A meta-verifier checks that criticisms are real; analysis quality rose from 0.85 to 0.96 with score accuracy unchanged — [arXiv 2511.22570](https://arxiv.org/pdf/2511.22570)
- Starts with 17,503 problems and expert-scored proofs. "In our last two training iterations, this fully automated pipeline replaced human annotation entirely." — [arXiv 2511.22570](https://arxiv.org/pdf/2511.22570)
- Result: 118/120 on Putnam 2024 "with scaled test-time compute" — [arXiv 2511.22570](https://arxiv.org/pdf/2511.22570)

**DeepSeek-V3.2 (December 2025): the model builds environments**
- Agent writes environment, tools, task, solution and verifier, and raises difficulty step by step. Tasks the model never solves in 100 attempts are dropped. Yield: 1,827 environments, 4,417 tasks — [arXiv 2512.02556](https://arxiv.org/pdf/2512.02556)
- Other RL tasks: 24,667 code, 50,275 search, 5,908 code interpreter — [arXiv 2512.02556, Table 1](https://arxiv.org/pdf/2512.02556)
- On 50 sampled tasks, the synthesizing model (V3.2-Exp) scored 12% and the best rival 62%. RL on synthetic tasks alone improved three external agent benchmarks; RL limited to code and search did not improve them — [arXiv 2512.02556, section 4.3](https://arxiv.org/pdf/2512.02556)
- Post-training budget exceeds 10% of pre-training cost — [arXiv 2512.02556](https://arxiv.org/pdf/2512.02556)

**DeepSeek-V4 (2026)**
- Domain specialists are trained separately (SFT, then GRPO), then merged into one student by on-policy distillation from "more than ten teacher models", replacing the mixed RL stage — [arXiv 2606.19348](https://arxiv.org/pdf/2606.19348)
- The policy model is also the judge, trained by RL on rubrics, "with only a minimal set of diverse human annotations" — [arXiv 2606.19348](https://arxiv.org/pdf/2606.19348)
- In-house use, relevant to "AI helping build AI": 30 real internal R&D tasks, V4-Pro-Max passed 67% vs 80% for Opus 4.6 Thinking. Of 85 internal developers, 52% said it was ready to be their default coding model — [arXiv 2606.19348](https://arxiv.org/pdf/2606.19348)

### Inferences
- Pattern across every line: a **verifier the model cannot argue with** (Lean, unit tests) or, where that is missing, a trained verifier anchored by human labels. None removes the external anchor entirely.
- Prover V1's gains per iteration were +5.3, +2.1, +3.7 and +1.2 points. That suggests diminishing returns, not open-ended growth. Plan for a plateau after a few rounds.
- SPCT's training is about 4,450 A100 GPU-hours (34.8 h x 128, my arithmetic).

### Gaps
- V4 and V4.1 reports give no RL compute in GPU-hours.
- No DeepSeek paper found tests these loops on 0.5B to 3B models, except distillation to 1.5B.

## 5. What is plausible on 0.5B to 7B models with one 12GB GPU? (my inference)

### Takeaway
**This section is inference unless a source is linked.** The transferable core is: build verified tasks, sample, keep what passes, retrain, promote only through an independent held-out gate. Distill from a stronger teacher first; use RL as a second step. What does not transfer is long-horizon agentic RL at DeepSeek's scale and kernel or infrastructure RSI by the small model itself.

### Cited Findings
- Unsloth's guide says QLoRA 4-bit needs roughly as many GB of VRAM as the model has billions of parameters, that 5GB is enough for models up to 1.5B, and that GRPO is advised only from 1.5B up. It suggests at least 300 steps and 500 rows (read via page summarizer; vendor guidance, not a measurement on a 3060) — [Unsloth RL guide](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide)

### Inferences

| Mechanism (source) | On 12GB | Why |
|---|---|---|
| Expert iteration: sample, test, keep passing, fine-tune (Prover V1) | **Plausible, best first experiment** | Shown at 7B with a hard verifier. Generation and training can alternate, so they never share VRAM. Swap Lean for unit tests |
| Distillation from a stronger teacher (R1) | **Plausible, best expected gain** | SFT only. DeepSeek's own data shows it beating RL on small models. But this is teacher transfer, not self-improvement: measure it separately |
| GRPO with rule-based reward (DeepSeekMath) | **Plausible at 1.5B to 3B with QLoRA; tight at 7B** | No critic model. Short contexts and small groups, far below the 64 samples used at 7B |
| Synthetic tests filtered against correct and wrong solutions (R1) | **Plausible, high value** | Mostly CPU work |
| Task construction rewarded for difficulty and correctness (V4.1, V3.2) | **Partly** | The build, check, repair, filter pipeline works with a large API model as constructor. Training a 1.5B to 7B model to be the constructor is an open hypothesis |
| "Drop tasks never solved in N tries" filter (V3.2) | **Plausible** | Cheap curriculum control. Also drop tasks always solved |
| Merging checkpoints between RL runs (V4.1) | **Plausible** | Cheap CPU operation with LoRA adapters; no evidence at this scale |
| Specialists merged by on-policy distillation (V4) | **Cloud step** | Needs teacher and student together. Fits the lab's security/statistics/maths/code split |
| Generator and verifier improving each other (Math-V2) | **Risky** | Depends on a strong base and expert labels. A weak judge gets exploited |
| Self-written judging criteria (SPCT) | **Not locally** | Shown at 27B on 128 A100s |
| Long-horizon agentic RL (V4.1) | **No** | Depends on millions of sandboxes, up to 1M-token contexts and large models |
| Kernel/infrastructure RSI (1214, Armil) | **Not with the small model** | A frontier model can optimize the lab's training code, under Armil-style per-operator checks |

Design rules that follow from the evidence:
1. Promote a new checkpoint only on a frozen held-out set the loop never sees. Repeat with several seeds, because gains per round may be only 1 to 5 points.
2. Always run controls: base model, teacher distillation alone, and the loop alone. Otherwise a distillation gain will be mistaken for self-improvement.
3. Treat reward hacking as expected. Sandbox with restricted network, strip Git history and solution traces, and count crashes as failures (all in the V4.1 report, for training or evaluation). Also keep the test files out of the model's reach (my addition).
4. Prefer domains with executable verifiers. Code, maths with checkable answers and statistics by simulation qualify; security needs purpose-built sandboxed targets; drone design needs a simulator as verifier.
5. Set a stop rule for a plateau, and spend the next effort on new tasks or a better verifier rather than more rounds. DeepSeek credits data and environments, not algorithms, for its V4.1 gains.

### Gaps
- No experiment was run here. VRAM and speed on the RTX 3060 for each Qwen2.5-Coder size must be measured.
- No DeepSeek evidence supports "high domain precision" from self-improvement alone at 0.5B to 7B. That is the hypothesis the lab would test.
