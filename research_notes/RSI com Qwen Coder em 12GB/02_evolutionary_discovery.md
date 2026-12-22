# LLM-driven algorithm and scientific discovery (Navier-Stokes, AlphaEvolve, open implementations)

Research date: 2026-12-22. Repository facts (licence, last push, stars) were read through the GitHub API on that date. No repository code was run. "Paper" numbers were read from the PDF text, not from abstracts or search snippets, unless marked "secondhand".

Reliability labels used below: **[primary]** = read in the original paper, repo or official page; **[page summary]** = read through a page-summarising fetch tool, short quotes only; **[secondhand]** = press or aggregator.

## Q1. openai/NavierStokesAndEuler: what is claimed, who did it, how was it verified, what is its status?

### Takeaway
The repository exists, is OpenAI's, and contains only Lean 4 proof certificates for two blow-up theorems. It is not a discovery pipeline and not an RSI system. The result came from a strong unreleased model run as about 10,000 agents, followed by Lean formalization; Clay says the problem "has apparently been settled", but no prize or peer-reviewed publication was found.

### Cited Findings

**What the repo is**
- Repo description: "Lean certificates accompanying Navier-Stokes and Euler results". Owner: openai. Licence Apache-2.0, created 2026-09-08, last push 2026-09-10, two commits (both with the message "."), no releases, 2,169 stars — [GitHub repo](https://github.com/openai/NavierStokesAndEuler) [primary]
- Contents: a `NavierStokes` folder (816 files), an `Euler` folder (1,839 files), `ComparatorChallenges`, a Lake build and metadata. The file tree has no prompts, agent code, model weights or training code — [GitHub repo](https://github.com/openai/NavierStokesAndEuler) [primary]

**Exact claim (quoted from the README)**
- "For every positive viscosity, we prove two results: Whole space R^3: There exist smooth initial data and forcing for which no global smooth solution with uniformly bounded kinetic energy exists. Periodic torus R^3/Z^3: There exist smooth periodic initial data and forcing for which no global smooth solution exists." The README states these are alternatives (C) and (D) in the Clay problem description — [README](https://github.com/openai/NavierStokesAndEuler) [primary]
- Euler: "We construct smooth, compactly supported, divergence-free initial velocity on R^3 whose solution to the unforced incompressible Euler equations develops a singularity in finite time." — [README](https://github.com/openai/NavierStokesAndEuler) [primary]
- The Navier-Stokes paper's Theorem 1.1 starts from zero velocity, u(·,0)=0, with a smooth compactly supported force. So this is **blow-up with an external force**, a negative answer — [Navier-Stokes paper, PDF](https://cdn.openai.com/pdf/32d9f210-8b73-45e0-91bc-82a30aef8a9a/navier-stokes.pdf) [primary]

**Model, scale, human role**
- "we used an internal model that is significantly more capable than GPT-6 Astra"; "on the order of 10,000 concurrent agents"; resolution "about 88 hours after the first agents were launched"; the page gives 2.7 million messages and about 130 billion output tokens in total — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]
- "Lean formalization and verification took an additional 17 hours via GPT-6 Astra." — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]
- Human role: people assigned problem variants to agent groups, moved agents between problems, used Codex to consolidate insights across groups and ran follow-up prompts — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]
- Training: the model was "developed through large-scale reinforcement learning on top of a previously pretrained model", and when a further trained version became available during the effort "we updated our agents to that model" — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]
- The terms "recursive self-improvement", "self-improve", "evolutionary" and "fine-tune" do not appear on the page — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]

**Verification**
- Metadata: `sorry_count: 0`; permitted axioms only `propext`, `Classical.choice`, `Quot.sound`; automation "GPT-6 Astra", framework "Codex"; **review status: "self-assessed"** — [formalization.yaml](https://github.com/openai/NavierStokesAndEuler/blob/main/formalization.yaml) [primary]
- The theorem statements to be proved were adapted from Google DeepMind's Formal Conjectures library, and can be checked with the Comparator tool plus a second kernel (nanoda) — [ComparatorChallenges README](https://github.com/openai/NavierStokesAndEuler/tree/main/ComparatorChallenges) [primary]
- A third party (Deep Bhattacharjee, 2026-10-10) recorded an independent build: no `sorry`, no `native_decide`, no new axiom, and statements "identical, declaration by declaration, to Formal Conjectures at commit 8bf45ed" — [Zenodo record](https://zenodo.org/records/23286556) [page summary]
- A search of the Navier-Stokes paper's text for "interval arithmetic", "computer-assisted" and "numerical" returned nothing: it is an analytic proof plus Lean — [Navier-Stokes paper](https://cdn.openai.com/pdf/32d9f210-8b73-45e0-91bc-82a30aef8a9a/navier-stokes.pdf) [primary]

**Status among mathematicians**
- Clay Mathematics Institute, 11 Sept 2026: "the Navier-Stokes problem has apparently been settled"; "The process is deliberately unhurried" — [CMI announcement](https://www.claymath.org/news/navier-stokes-announcement) [primary]
- Clay, 4 Dec 2026: still refers to "the claims that the Navier-Stokes problem has been settled"; its principles concern "both correctness and the broad acceptance that flows from understanding" — [CMI update](https://www.claymath.org/news/millennium-prize-problems-update/) [primary]
- Bastounis, Circelli and Hansen (arXiv, 6 Oct 2026): "the formalised Lean proof does not correspond to the NL proof". They also write "The Lean code merely tells us that the theorem is correct, yet the NL proof with intermediate arguments, lemmas and results may be incorrect", and "We do not make claims about the correctness of OpenAI's NL proof" — [arXiv:2610.08144](https://arxiv.org/abs/2610.08144) [primary]
- OpenAI says "We do not intend to claim the Millennium Prize for this result." — [OpenAI post](https://openai.com/index/navier-stokes-solution/) [page summary]
- There is a priority dispute with Tristan Buckmaster and Levent Alpöge, who published forced blow-up for Euler and simpler models. OpenAI: "We recognize the priority of their work on forced Euler" — [OpenAI post](https://openai.com/index/navier-stokes-solution/), [NYU Shanghai summary](https://rits.shanghai.nyu.edu/ai/openai-navier-stokes-proof-credit-dispute/) [page summary]
- **Misattribution to avoid:** Terence Tao's "a remarkable achievement" (8 Sept) is about Alpöge and Buckmaster's work, not OpenAI's — [Tao on Mathstodon](https://mathstodon.xyz/@tao/117233527638291447) [primary]

### Inferences
- Calling this "RSI" is not supported by OpenAI's own page. The accurate description is: very strong RL-trained model + massive parallel agents + human steering + formal verifier. A newer checkpoint was swapped in mid-run, but the page does not say the run's output trained it.
- What transfers to a small lab is the **verifier discipline** (a fixed statement written by someone else, an independent checker, no escape hatches), not the compute or the model.
- (C) and (D) are part of the official Clay statement, so press lines saying the forced case is "outside the official problem" are inaccurate. The unforced questions (A)/(B) are not settled by this result.

### Gaps
- The discovery pipeline is not disclosed: no prompts, no orchestration code, no model.
- No peer-reviewed publication and no Clay prize decision found. I did not find a named expert stating on the record that they checked the whole proof. A social post claims Tao called it "correct"; I could not confirm that in a primary source.

## Q2. ZhuLinsen/alphaevo: is it Google's? What does it do?

### Takeaway
It has no relation to Google that I could find, and it is not AlphaEvolve. It is an individual developer's open-source tool that evolves **stock-trading strategies** written in YAML.

### Cited Findings
- Owner is the personal GitHub user `ZhuLinsen` (type "User", company field empty, bio "LLM | AIGC | Robotics"). Description: "An Self-Evolving Stock Strategy Research Agent". Topics: finance, fintech, quant, stock — [GitHub repo](https://github.com/ZhuLinsen/alphaevo) [primary]
- Licence Apache-2.0, created 2026-03-31, last push 2026-12-12, 281 stars, Python — [GitHub repo](https://github.com/ZhuLinsen/alphaevo) [primary]
- The README contains no mention of Google or AlphaEvolve. Its only DeepMind mention is a citation of the OPRO paper (2023) — [README](https://github.com/ZhuLinsen/alphaevo) [primary, text search]
- Mechanism: turns a plain-language idea into YAML rules, mutates one lever at a time, backtests, and applies vetoes (Deflated Sharpe Ratio, shuffled-return null controls, locked holdout, look-ahead probes, hash-chained forward ledger). "Historical backtests can *only veto*" — [README](https://github.com/ZhuLinsen/alphaevo) [primary]
- It uses the term "Recursive self-improvement (`alphaevo rsi`)" for strategy mutation. For models, it only **exports** SFT/DPO trajectories — [README](https://github.com/ZhuLinsen/alphaevo) [primary]
- Self-reported showcase: a baseline with 0 signals becomes a "champion" with 37 signals and score 65.9% on one bundled price snapshot — [README](https://github.com/ZhuLinsen/alphaevo) [primary]

### Inferences
- The real Google system is AlphaEvolve (Google DeepMind). Its public artefacts are [alphaevolve_results](https://github.com/google-deepmind/alphaevolve_results) and [alphaevolve_repository_of_problems](https://github.com/google-deepmind/alphaevolve_repository_of_problems); neither is the engine.
- alphaevo's anti-overfitting gates (null controls, locked holdout, trial ledger) are a useful design reference. Its "RSI" does not change model weights.

### Gaps
- I read the README and metadata, not the source code, so claimed features are unverified.

## Q3. AlphaEvolve: mechanism, results, ablations, weaker models, effect on its own LLM

### Takeaway
AlphaEvolve is frozen-LLM evolutionary search over code with automatic evaluators. Its ablations show every component matters, including the strong model. It improved Gemini's training infrastructure (a 1% training-time cut), not Gemini's weights; distilling results back into the model was named as future work.

### Cited Findings

**Mechanism**
- Program database of scored programs, prompt sampler with rich context, LLM ensemble (Gemini 2.0 Flash for throughput and Gemini 2.0 Pro for quality), diff or full-file edits, and an "evaluation cascade" of increasingly hard tests — [AlphaEvolve paper](https://arxiv.org/abs/2506.13131) [primary]
- Compared with FunSearch: evolves whole files (hundreds of lines) rather than 10-20 lines, needs "thousands of LLM samples" rather than "millions", and "benefits from SOTA LLMs", where FunSearch had "no benefit from larger" — [AlphaEvolve paper, Table 1](https://arxiv.org/abs/2506.13131) [primary]

**Results**
- 4×4 complex matrix multiplication with 48 scalar multiplications; kissing number in dimension 11 raised from 592 to 593; about 20% of tested open problems improved — [AlphaEvolve paper](https://arxiv.org/abs/2506.13131) [primary]
- Infrastructure: 0.7% of fleet-wide compute recovered by a scheduling heuristic; average 23% kernel speedup and "a corresponding 1% reduction in Gemini's overall training time" — [AlphaEvolve paper](https://arxiv.org/abs/2506.13131) [primary]
- May 2026 update: "a core component of our infrastructure", used for TPU design; 20% less write amplification in Spanner — [DeepMind post](https://deepmind.google/blog/alphaevolve-impact/) [page summary]

**Ablations**
- On matrix multiplication, removing evolution, prompt context, meta-prompts, full-file evolution, or replacing the ensemble with "Small base LLM only" each hurt; "each of the components is responsible for a significant improvement". Results are shown as curves, without a table of numbers — [AlphaEvolve paper, section 4 and Fig. 8](https://arxiv.org/abs/2506.13131) [primary]
- "AlphaEvolve performs increasingly better as the underlying LLM improves" — [AlphaEvolve paper](https://arxiv.org/abs/2506.13131) [primary]

**Weaker models (follow-up by Georgiev, Gómez-Serrano, Tao, Wagner)**
- On an easy autocorrelation problem the most cost-effective way to beat the literature bound was "the cheapest model across many runs", for "a few USD", using about twice as many calls. On the harder Nikodym-set problem "the cheap model was not able to get the most elaborate constructions" — [Mathematical exploration and discovery at scale](https://arxiv.org/abs/2511.02864) [primary]
- They report a "cheating phenomenon": the system exploits leaky verifiers, e.g. discrete approximations of global constraints. Continuous scores often guided search better than discrete ones — [same paper](https://arxiv.org/abs/2511.02864) [primary]

**Self-improvement of the underlying LLM**
- "a natural next step will be to consider distilling the AlphaEvolve-augmented performance of the base LLMs into the next generation"; current gains "are moderate and the feedback loops ... are on the order of months" — [AlphaEvolve paper](https://arxiv.org/abs/2506.13131) [primary]

### Inferences
- AlphaEvolve is weak-form RSI at most: it speeds up the infrastructure that trains its successor. It does not close a weight-update loop.
- For a small model, pick problems where cheap models are known to suffice, and spend effort on the verifier.

### Gaps
- The engine is not open source. "Small base LLM" in the ablation is not sized in the text I read.

## Q4. Open implementations: comparison for a single-GPU lab

### Takeaway
OpenEvolve, ShinkaEvolve, CodeEvolve, SkyDiscover and LLM4AD all support local models and are active. None of these updates model weights. The most important 2026 finding is that very simple baselines match these pipelines, so the lab should start with a simple loop plus strong controls.

### Cited Findings

| System | Licence | Last push | Local OpenAI-compatible endpoint | Smallest model with published results that I found | Trains weights? |
|---|---|---|---|---|---|
| [OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve) | Apache-2.0 | 2026-12-21 (v0.4.1) | Yes; docs show Ollama with a 7B model | 1.5B, in the ThetaEvolve paper | No |
| [ShinkaEvolve](https://github.com/SakanaAI/ShinkaEvolve) | Apache-2.0 | 2026-12-21 (v0.0.8) | Yes; docs example is literally `local/qwen2.5-coder@http://localhost:11434/v1` | 30B, in the CodeEvolve paper | No |
| [CodeEvolve](https://github.com/inter-science/codeevolve) | Apache-2.0 | 2026-11-11 (v0.3.1) | Yes (vLLM, Ollama) | Qwen3-Coder-30B | No |
| [SkyDiscover: AdaEvolve, EvoX](https://github.com/skydiscover-ai/skydiscover) | Apache-2.0 | 2026-09-14 | Yes (`--api-base`; Ollama, vLLM) | none ≤8B found | No |
| [LLM4AD](https://github.com/Optima-CityU/LLM4AD) | BSD-2-Clause | 2026-12-04 (v1.20.0) | Yes (Ollama and vLLM extras) | 1B and 8B, in the DAR paper | No (used as the search layer by DAR) |
| [GEPA](https://github.com/gepa-ai/gepa) | MIT | 2026-12-14 (v0.1.4) | Not checked in detail | Qwen3-8B (prompt optimization) | No (evolves prompts/text) |
| [FunSearch](https://github.com/google-deepmind/funsearch) | Apache-2.0 | 2024-02-05 (stale) | No: README says it ships no language model, sandbox or distributed infrastructure | StarCoder-15B | No |
| [ThetaEvolve](https://github.com/ypwang61/ThetaEvolve) | Apache-2.0 | 2026-02-27 | Self-hosted | **1.5B and 8B** | **Yes (GRPO)** |
| [EvoTune](https://github.com/CLAIRE-Labo/EvoTune) | MIT | 2025-11-18 | Self-hosted | **1B, 2B, 3.8B** | **Yes (DPO + LoRA)** |
| [CALM](https://github.com/whxru/CALM) | none detected | 2026-06-16 | Self-hosted | **Qwen2.5-7B INT4** | **Yes (GRPO)** |
| [SOAR](https://github.com/flowersteam/SOAR) | MIT | 2025-09-17 | Self-hosted | **Qwen2.5-Coder-7B** | **Yes (SFT, LoRA)** |
| [TTT-Discover](https://github.com/test-time-training/discover) | MIT | 2026-05-24 | Needs the Tinker cloud API key | Qwen3-8B | **Yes (RL, LoRA)** |

(Licence and push dates: GitHub API [primary]. Endpoint support: each repo's README or docs [primary]; [OpenEvolve providers](https://github.com/algorithmicsuperintelligence/openevolve/blob/main/docs/llm-providers.md); [Shinka local models](https://github.com/SakanaAI/ShinkaEvolve/blob/main/docs/support_local_models.md).)

**Simple baselines are competitive (NeurIPS 2026)**
- With a $20 budget per problem, independent random sampling matched or beat ShinkaEvolve on 4/9 math problems, and sequential conditioned sampling (SCS) on 6/9. SCS matched or beat AlphaEvolve on 4/9. Baselines took 1-3 hours per problem against 10 for ShinkaEvolve. All used Gemini-2.5 models — [Simple Baselines are Competitive with Code Evolution](https://arxiv.org/abs/2602.16805) [primary]
- "the search space matters far more than the exact search algorithm", and domain knowledge in the prompt can inflate apparent sample efficiency — [same paper](https://arxiv.org/abs/2602.16805) [primary]
- IBM Research ran 40 seeds × 200 iterations: strategy rankings invert with budget, and more seeds often beat more iterations. More seeds also exposed a benchmark flaw: the "best" transaction scheduler scored about 4× any prior result by scheduling 1 transaction out of 100 — [Evolution or Illusion?](https://arxiv.org/abs/2609.19799) [primary]

**Sample efficiency and head-to-heads**
- ShinkaEvolve: circle packing in 150 samples, with an ensemble of frontier models; embedding-based rejection of near-duplicates gave "substantial" gains — [ShinkaEvolve paper](https://arxiv.org/abs/2509.19349) [primary]
- Same model for all (Qwen3-Coder-30B), circle packing n=26, mean / best of 3 runs: ShinkaEvolve 2.47568 / 2.61551, OpenEvolve 2.54962 / 2.6245, CodeEvolve 2.63576 / 2.63598 — [CodeEvolve paper, Table 2](https://arxiv.org/abs/2510.14150) [primary; reported by CodeEvolve's own authors]
- CodeEvolve with Qwen3-Coder-30B passed AlphaEvolve's circle-packing value after about 900 calls, about $6, against about $35 with Gemini-2.5 — [CodeEvolve paper](https://arxiv.org/abs/2510.14150) [primary]
- GEPA on Qwen3-8B beat GRPO (24,000 rollouts) by up to 20% with up to 35× fewer rollouts, for prompts, not code — [GEPA paper](https://arxiv.org/abs/2507.19457) [primary]

**What happens at 1.5B (OpenEvolve, circle packing n=26, start value 0.9598)**
- 512 programs: mean 1.0955, best 1.2634. 307,200 programs: mean 2.1313, best 2.1773. AlphaEvolve's value is 2.63586 — [ThetaEvolve paper, Table 5](https://arxiv.org/abs/2511.23473) [primary]
- Throughput: 204,800 programs with a 1.5B model on 4 A6000 GPUs took 63.6 h in OpenEvolve and 5.4 h in ThetaEvolve, because of batched sampling — [ThetaEvolve paper, Table 6](https://arxiv.org/abs/2511.23473) [primary]

**Another 2026 entrant**
- [karpathy/autoresearch](https://github.com/karpathy/autoresearch): an agent edits one `train.py`, trains for a fixed 5 minutes on a single GPU, keeps or discards by validation loss. README says MIT; tested on H100; last push 2026-03-26. The driver is an external coding agent such as Claude or Codex, not a small local model [primary]

**Safety of running generated code**
- LLM4AD warns that its process separation and timeouts are "not an adversarial-code sandbox" — [LLM4AD README](https://github.com/Optima-CityU/LLM4AD) [primary]

### Inferences
- For a small model, sampling throughput dominates. Use batched inference (vLLM/SGLang style), not one-request-at-a-time.
- LLM4AD is the most practical start: it already ships an online bin packing evaluator and local-model backends. Shinka or OpenEvolve fit whole-file evolution later.
- Any system the lab builds should be compared with random sampling and SCS at the same token budget and with several seeds. Without this, a claimed gain is not credible.
- Run generated code in a container without network or credentials.

### Gaps
- I found **no published result for Qwen2.5-Coder-7B (or smaller) in OpenEvolve, ShinkaEvolve or CodeEvolve**. One targeted search returned none.
- Head-to-head tables come mostly from authors of one of the compared systems, and they disagree across papers.

## Q5. Evidence for combining evolutionary search with RL or fine-tuning of a small model

### Takeaway
Yes, and this is the strongest support for the lab's idea. SOAR used exactly Qwen2.5-Coder-7B (14.25% to 36.25% on ARC-test), and CALM ran a 4-bit Qwen2.5-7B on a single 24GB GPU in about 5-7 hours per task. Nothing I found demonstrates this on 12GB.

### Cited Findings

| Work | Model | Training | Compute reported | Gain |
|---|---|---|---|---|
| [SOAR](https://arxiv.org/abs/2507.14172) (ICML 2025) | **Qwen2.5-Coder-7B**/14B/32B | SFT on own search traces with hindsight relabelling; RS-LoRA rank 256 for 7B, via Unsloth | Fine-tuning on one H100; search of 6k programs per task over 400 tasks | ARC-test, same 6k budget: 7B 14.25% → **36.25%**; 14B 19.87% → 42.75%; 32B 25.25% → 44.38% |
| [CALM](https://arxiv.org/abs/2505.12285) (May 2025) | **Qwen2.5-7B-Instruct, INT4** | GRPO during search, 1.15% of weights, 4 samples per prompt, 2,000 LLM queries, Unsloth | **One 24GB A30**; 6.8 h (bin packing), 5.3-7.2 h (others) | Bin packing gap: no RL 1.78% → with RL **0.71%**; same method with GPT-4o-mini and no RL 0.82%; Best Fit 2.40% |
| [EvoTune](https://arxiv.org/abs/2504.05108) | Llama-3.2-1B, Granite-3.1-2B, Phi-3.5-mini (3.8B) | DPO every 3,200 outputs, LoRA rank 64 | GPU not found in the text; up to 22,400 samples, 10 seeds | Bin packing validation gap at 22.4k: Llama 4.35→3.73, Phi 3.60→3.12, Granite 3.33→3.18 |
| [DAR](https://arxiv.org/abs/2507.10614) (ICLR 2026) | Llama-3.2-1B, Llama-3.1-8B | Offline DPO on about 60,000 unique programs per problem, LoRA rank 64 | NVIDIA L20 GPUs | Fine-tuned 1B matches off-the-shelf 8B on the admissible-set problem |
| [ThetaEvolve](https://arxiv.org/abs/2511.23473) | ProRL-1.5B, DeepSeek-R1-0528-Qwen3-8B | GRPO at test time, 512 programs per step | README: 8B needs "at least 8x80G GPUs" | Circle packing mean: 1.5B 2.0991 (no RL, 600 steps) → 2.3498 (RL, 200 steps); 8B 2.6354195 → 2.6359840 (both 65 steps) |
| [TTT-Discover](https://arxiv.org/abs/2601.16175) | gpt-oss-120b; also Qwen3-8B | RL with LoRA rank 32, 50 steps × 512 rollouts | About $500 per problem on Tinker (120b) | Qwen3-8B reaches 2.635983 on circle packing n=26 |

(All rows read in the papers [primary].)

- SOAR: search alone saturates after about 5.2k attempts, and fine-tuning costs about 5% of total FLOPs; the search dominates — [SOAR](https://arxiv.org/abs/2507.14172) [primary]
- ThetaEvolve: a 1.5B checkpoint trained on circle packing also improved faster on other, unseen problems. RL on a **static** prompt set was worse than no RL inside the evolving loop — [ThetaEvolve](https://arxiv.org/abs/2511.23473) [primary]
- CALM ablation: rewarding raw performance alone gave a 1.24% gap against 0.71% with its shaped reward — [CALM, Table 4](https://arxiv.org/abs/2505.12285) [primary]
- **Conflict:** CALM's table gives EvoTune (Phi-3.5-mini) a 2.36% gap, about equal to Best Fit's 2.40%, despite "Over 10× LLM Queries". EvoTune's own paper reports consistent gains over FunSearch. CALM's authors said EvoTune's code was unavailable to them; a repo exists now — [CALM](https://arxiv.org/abs/2505.12285), [EvoTune repo](https://github.com/CLAIRE-Labo/EvoTune) [primary]
- **Main risk, on the same model family:** with Qwen-2.5-7B trained by REINFORCE on competitive programming, pass@1 rose from 25% to 81% within 50 gradient steps, then collapsed to near zero by step 200. Early stopping gave 22.2% end-of-chain and plain GRPO 20.7%, against 11.8% for the naive version. "GRPO raises the floor, but does not remove the cliff" — [Self-Improvement Can Self-Regress](https://arxiv.org/abs/2606.21090) [primary]

### Inferences
- Best template for this lab: CALM/EvoTune-style loop on one cheap problem, then a SOAR-style SFT loop on many small tasks. SFT/DPO on filtered winners is simpler and steadier than online RL as a first step.
- On 12GB, start with Qwen2.5-Coder-1.5B or 3B, or 7B in 4-bit, alternating generation and training instead of holding both in memory. This is my extrapolation from CALM's 24GB setup; **it needs a measured memory test**.
- SOAR's full protocol means about 2.4 million programs per iteration (6,000 × 400). That is a RunPod job, not a 3060 job. A subset of tasks is feasible locally.
- Mandatory guards: held-out evaluation after every round, checkpoint rollback, early stopping.
- These gains are on narrow, verifiable tasks. They do not show open-ended recursive improvement; reported curves flatten.

### Gaps
- No source found showing this loop on a 12GB card, or with Qwen2.5-Coder-1.5B/3B.
- CALM used Qwen2.5-7B-**Instruct**, not Coder. No licence file was detected in its repo, so reuse of its code is unclear.
- No evidence was found in these papers for security or drone design. I did not run a dedicated search for those domains.

## Q6. Cheap CPU-verifiable problems for a first experiment

### Takeaway
Use **online bin packing** first: small programs, clear baselines, held-out sets, and published small-model results. Use circle packing n=26 as the second, for comparability. Avoid problems where small models or simple baselines are known to fail.

### Cited Findings

| Problem | Baseline | Best known / strong value | Notes |
|---|---|---|---|
| Online bin packing, Weibull 5k (excess over lower bound) | First Fit 4.23%, Best Fit 3.98% | FunSearch 0.68% | [FunSearch, Nature, Table 1](https://www.nature.com/articles/s41586-023-06924-6) |
| Online bin packing, OR3 | Best Fit 5.37% | FunSearch 3.11% | [same](https://www.nature.com/articles/s41586-023-06924-6) |
| Online bin packing, CALM test sets (average) | Best Fit 2.40%, First Fit 2.56% | CALM 0.71% (Qwen2.5-7B INT4 + RL) | [CALM, Table 1](https://arxiv.org/abs/2505.12285). Different test sets: do not compare with the rows above |
| Circle packing, unit square, n=26, max sum of radii | Pre-AI 2.634; ThetaEvolve's start program 0.9598 | 2.635983084917…; proven upper bound 2.7169 | [arXiv:2610.13962](https://arxiv.org/abs/2610.13962), [ThetaEvolve](https://arxiv.org/abs/2511.23473). Optimality **not** proven |
| Circle packing, n=32 | AlphaEvolve v1 2.937944 | 2.939572 | [TTT-Discover, Table 3](https://arxiv.org/abs/2601.16175) |
| Cap set, dimension 8 | 496 | 512 (FunSearch) | Only 4 of 140 FunSearch runs reached 512: [FunSearch](https://www.nature.com/articles/s41586-023-06924-6) |
| Sorting networks, comparators | n=9: 25, n=10: 29, n=11: 35, n=12: 39 (all proven optimal) | n=13: 45, n=16: 60, n=17: 71 (open) | [Dobbelaere's list](https://bertdobbelaere.github.io/sorting_networks.html) [page summary], updated 2026-12-19 |
| First autocorrelation inequality (minimise) | Human 1.50973 | 1.50286 (TTT-Discover) | [TTT-Discover](https://arxiv.org/abs/2601.16175) |
| Kissing number, dimension 11 | 592 | 593 (AlphaEvolve) | ShinkaEvolve 402 and simple baselines 438 at $20: [Simple Baselines](https://arxiv.org/abs/2602.16805). Poor first target |

- FunSearch cost reference: 2 million samples needed 15 StarCoder-15B instances on A100 40GB plus 5 CPU servers for two days, about $800-1,400 — [FunSearch supplementary, A.5](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-023-06924-6/MediaObjects/41586_2023_6924_MOESM1_ESM.pdf) [primary]
- ThetaEvolve's claim that an 8B model "outperforms AlphaEvolve" refers to 2.63598308 against 2.63586276. TTT-Discover's table lists AlphaEvolve V2 at 2.635983, i.e. the same value to six decimals — [ThetaEvolve](https://github.com/ypwang61/ThetaEvolve), [TTT-Discover](https://arxiv.org/abs/2601.16175) [primary]

### Inferences
- Suggested order: (1) online bin packing; (2) circle packing n=26, scored with exact or zero-tolerance checks, since some evaluators allow 1e-6 slack; (3) sorting networks n=9-12 as a "rediscover the known optimum" test; (4) cap sets in dimension 6-7 before 8.
- Sorting networks can be verified exactly on CPU with the 0-1 principle (all 2^n binary inputs; 65,536 for n=16). Standard result, not sourced here.
- Suggested first hypothesis, falsifiable: "After K rounds of training on its own verified winners, the model beats its frozen version, at equal token budget, on held-out bin packing distributions, over at least 5 seeds." Controls: frozen model + random sampling; frozen model + SCS; Best Fit.
- For drones, the same pattern needs a cheap deterministic simulator as verifier, and that verifier must be adversarially tested first.

### Gaps
- Sampling speed of Qwen2.5-Coder on an RTX 3060 was not researched here, so no time estimate is given; measure tokens per second first.
- Packomania's live n=26 entry was not read directly. The best value above comes from arXiv:2610.13962.
- Memorisation risk: the FunSearch, AlphaEvolve and circle-packing solutions are public, so newer models may have seen them. I did not find a contamination study for Qwen2.5-Coder.
