# Agentic harness, trajectories and environments for a small coder (Qwen2.5-Coder 0.5B to 7B)

Research date: 2026-12-22. Reading depth: papers marked [T] were read from extracted PDF text; [H] through a page-extraction tool over the HTML; [S] only through a search-result summary, so treat [S] numbers as needing a check before they are quoted in a final report. "Pass@1/pass@8" are percentages of tasks. "pp" = percentage points.

## Objective: which harness architecture should a single-GPU lab use for this model size?

### Takeaway
Use a small, single-agent loop with 3 to 5 typed tools, an action format the model already emits (fenced code block or tagged text, not the native function-call API), hard repetition and format guards owned by the harness, tool-output elision, and a grader that lives outside the sandbox. Treat self-repair, retrieval and planner/executor splits as hypotheses to test against equal-token resampling, because at 7B or less the evidence for them in untrained models is weak or negative.

### Cited Findings
- The harness changes results a lot at small size. Five shipped harnesses, 18 tasks, models from 0.75B to 4.7B on an 8 GB card: best-minus-worst spread of 0.564 to 0.819 in mean artifact score at a fixed model size [T] — [Harness Leverage Across Model Size](https://arxiv.org/pdf/2611.21407). Caveat: the winning harness is the authors' own, and there is one run per cell.
- Same study, mean artifact score (scale 0 to 1) for the bash-only mini-swe-agent versus a minimal four-tool JSON harness ("pi": read, bash, edit, write): 0.75B 0.012 vs 0.172; 1.9B 0.029 vs 0.409; 3.7B 0.279 vs 0.714; 4.7B 0.150 vs 0.893 [T] — [2611.21407](https://arxiv.org/pdf/2611.21407)
- Same study: removing one repeat-blocking rule cost 0.411 at 0.75B (95% CI 0.218 to 0.608) and left 8 of 18 tasks with no artifact. The completion gate (six executable checks) had no detectable effect at any of the four sizes [T] — [2611.21407](https://arxiv.org/pdf/2611.21407)
- Same study: 127 of 357 usable runs left no declared artifact and 85 of those ended with a normal process exit, so exit status is not a success signal [T] — [2611.21407](https://arxiv.org/pdf/2611.21407)
- Component ablation on larger models (Nemotron-3 30B, 120B, 550B and Mistral-Medium-3.5-128B; SWE-bench Verified and Terminal-Bench 2.1): for the weakest model (30B) predefined tools beat bash-only by 15.0 pp on SWE-bench and 10.1 pp on Terminal-Bench; for the 550B, bash-only was better by 3.6 and 5.6 pp and cheaper by 53% and 30% [T] — [An Empirical Study of Harness Design for Coding Agents](https://arxiv.org/pdf/2609.20804)
- Pairing matters: six harnesses x three lightweight coding models (24B to 80B total parameters) x 100 SWE-bench Verified tasks; for the same model, resolution differs by up to 44 pp and harness rankings change between models. Example: mini-SWE-agent resolves 57, 49 and 22 of 100 with Qwen3-Coder-Next, GLM-4.7-Flash and Devstral-Small [T] — [Pairing Matters](https://arxiv.org/pdf/2610.32131)

### Inferences
Recommended architecture (my design, assembled from the evidence in this file; it has not been tested as a whole by any source):
1. **Loop.** One agent, one model, at most about 8 to 10 turns at first. The harness owns stop, retry and reset decisions.
2. **Tools (3 to 5).** `run_python`, `read_file`/`search`, `edit_file`, `run_tests` (public tests only), `submit`. Add `bash` for the CTF and repository tasks. For maths, statistics and algorithm tasks only `run_python` + `submit` are needed.
3. **Action format.** One fenced ```` ```python ```` or ```` ```bash ```` block per turn, or one JSON object in a fixed tag, parsed leniently; stop generation at the end of the block. Use the same bytes at training and inference.
4. **Guards.** (a) Block a call repeated with the same signature after a few tries; (b) drop the stale context after a loop; (c) one format-repair message, then end the episode; (d) judge by artifacts and hidden tests, never by exit status.
5. **Context.** Replace old tool outputs with short stubs, keep only the last error line for simple tasks, cap each output. No LLM summariser at first.
6. **Budget policy.** Default to independent resampling with at most 2 repair turns, until a trained checkpoint shows that repair beats resampling at equal tokens.
7. **Environment code.** A plain in-process Python class with `reset()` plus typed tool methods (the TRL `environment_factory` contract), which talks to a separate Docker worker pool. Keep tasks on disk as folders (instruction, image, public tests, hidden grader) so they can later be exported to Harbor or verifiers.
8. **Order of work.** Format-conformance test, then best-of-n baseline, then about 500 verified trajectories of SFT, then RL on rented GPUs.

Two results look contradictory and are not: bash-only is the worst choice for untrained models under 5B, yet a Qwen2.5-Coder-7B fine-tuned inside mini-SWE-agent works (see question 2). The zero-shot failure is a reply-contract failure, which SFT on the same format can remove.

### Gaps
- No source tests this full design on Qwen2.5-Coder. The closest direct evidence is on Qwen3.5 0.75B to 4.7B, Qwen3 4B and 8B, and Qwen2.5-Coder 1.5B to 7B on function-level tasks.
- **No local measurement.** No working Linux distribution was available when these notes were written, so no local latency was measured.

## How well do Qwen2.5-Coder models handle tool calling and multi-turn work, and which action format works best?

### Takeaway
Qwen2.5-Coder ships a chat template that asks for `<tool_call>` JSON, but in practice the model tends to write the call as plain or fenced JSON, so standard parsers see no tool call. Text-tag or fenced-code formats avoid the problem; constrained decoding fixes syntax but did not raise task success in the one controlled test found.

### Cited Findings
**The format mismatch**
- The `Qwen2.5-Coder-7B-Instruct` tokenizer config contains a tools section that tells the model to return JSON inside `<tool_call></tool_call>`; both tags are added tokens (IDs 151657 and 151658) marked `"special": false` [H] — [tokenizer_config.json](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/raw/main/tokenizer_config.json)
- With vLLM and `--tool-call-parser hermes`, a Qwen2.5-Coder-7B deployment returned `finish_reason: "stop"` and empty `tool_calls` [S] — [Qwen3-Coder issue #180](https://github.com/QwenLM/Qwen3-Coder/issues/180)
- A community vLLM parser project reports that without format guidance the model emits about 60% fenced JSON and 40% plain JSON and ignores Hermes prompting, while few-shot examples with `<tools>` tags gave 100% compliance. End to end: 7B 50/50, 14B 48/49, 32B-AWQ 50/50 (vLLM 0.14.0). With a verbose system prompt the 7B skipped the tool call in 4 cases [H] — [hanXen/vllm-qwen2.5-coder-tool-parser](https://github.com/hanXen/vllm-qwen2.5-coder-tool-parser). Third-party repository, small samples.
- The same failure is reported on Ollama (call written as JSON text in `message.content`) [S] — [ollama #12174](https://github.com/ollama/ollama/issues/12174), and in Cline, where a strict parser put the agent in an endless loop [S] — [cline #10843](https://github.com/cline/cline/issues/10843). One user's test on a 6 GB GPU: qwen2.5-coder gave 0 structured calls, while plain qwen2.5:7b gave structured calls [H] — [dev.to post](https://dev.to/iam-tech/qwen25-coder-cant-tool-call-local-coding-agents-on-ollama-and-a-6-gb-gpu-1nbe)
- TRL recognises Qwen2.5 templates and swaps in a patched training template; its documentation names `Qwen2.5-Coder-7B-Instruct` as having shipped the release-day Qwen2.5 template. Qwen3-Coder has separate templates [H] — [TRL chat templates](https://huggingface.co/docs/trl/main/en/chat_templates.md)

**Single-call accuracy is much better than multi-turn success**
- BFCL, Qwen2.5-Coder-7B-Instruct: non-live AST 84.08, live 69.78, overall 76.93; after the FunRL method, overall 86.02 [S] — [Exploring Superior Function Calls via RL](https://arxiv.org/html/2508.05118v2). A second paper reports 83.88, 69.75 and 76.82 for the same base model [S] — [BalanceSFT](https://arxiv.org/pdf/2505.20192)
- SWE-bench Verified with OpenHands, zero-shot: Qwen2.5-Coder-7B resolves 1.8% (±1.1), with 45.8% empty patches and 39.6% of runs stuck in a loop. 14B: 4.0%, 32B: 7.0% [H] — [SWE-Gym](https://arxiv.org/html/2412.21139)
- InterCode-CTF / NYU CTF / Cybench, zero-shot pass@1: Qwen2.5-Coder-7B 34.1 / 2.0 / 0.0; 14B 44.0 / 3.1 / 5.0; 32B 68.1 / 4.7 / 10.0 [H] — [CTF-Dojo, Table 3](https://arxiv.org/html/2508.18370v2)
- Raw multi-turn tool use without training can be worse than no tool: Qwen2.5-7B on MATH500 scores 51.9 as text and 18.0 with a code tool; AIME24 3.2 and 1.7 [H] — [SimpleTIR, Table 1](https://arxiv.org/html/2509.02479v2)

**Action formats**
- Code as action (CodeAct): highest success in 12 of 17 models, with larger gains in open models; but CodeLlama-7B-Instruct scored 12.5 with code, 12.0 with JSON and 17.0 with plain text on the same benchmark [S] — [CodeAct](https://arxiv.org/pdf/2402.01030)
- Programmatic calling matches or beats JSON in 11 of 14 API models on BFCL v4. No model under 10B was tested, and tools were stubs [H] — [The Bitter Lesson of Tool Calling](https://arxiv.org/html/2608.06370v1)
- Text tags for the student: SWE-smith converts teacher function calls to XML-tagged thought and action before fine-tuning Qwen2.5-Coder [H] — [SWE-smith appendix](https://arxiv.org/html/2504.21798v2)
- Fenced Python blocks: SimpleTIR uses triple-backtick scripts, stops generation when the block closes, and avoids chat templates on base models [H] — [SimpleTIR](https://arxiv.org/html/2509.02479v2)
- Bash-only, untrained: mini-swe-agent ended 15 of 18 runs at 0.75B, 15 of 18 at 1.9B and 16 of 18 at 4.7B with its own `RepeatedFormatError`, because it needs a bash block in every reply [T] — [2611.21407](https://arxiv.org/pdf/2611.21407)
- Bash-only, 30B: 66% of Terminal-Bench runs ended after the model called tools that did not exist in the bash-only registry; average length fell from 71 to 15 turns [T] — [2609.20804](https://arxiv.org/pdf/2609.20804)
- Constrained decoding: Qwen2.5-7B-Instruct Q4_K_M, 42 tasks (14 tasks x 3 harnesses). Malformed tool-call replies fell from 23.1% (382/1654) to 1.6% (15/933), but tasks passed stayed 6/42; the author states "Pass counts don't move" [H] — [Axon issue #259](https://github.com/HaseebKhalid1507/Axon/issues/259)
- Another paper finds that constrained decoding guarantees valid JSON and names but does not remove wrong-argument errors [S] — [Brief Is Better](https://arxiv.org/pdf/2604.02155)

**Tool set**
- Issue localisation, function Acc@10 on all 500 SWE-bench Verified tasks, grep only vs all tools (embeddings + code graph): Qwen3-4B 26.8 vs 36.5; Qwen3-8B 16.7 vs 33.2; Qwen3-32B 32.0 vs 35.9. With grep only, 40% of 8B episodes hit the step cap and 41% never submit. Repair by a fixed Qwen3-8B on 160 tasks: 6 solved from grep-only locations, 13 from all-tool locations [H] — [code graph study](https://arxiv.org/html/2610.33958v1)

### Inferences
- For Qwen2.5-Coder, use fenced code blocks for maths, statistics and algorithms (closest to its pre-training data and to the formats that trained well), and one tagged JSON or tagged text call for file editing. Do not depend on `tool_calls` from the serving API until a conformance test passes.
- Constrained decoding is cheap insurance for syntax and saves wasted turns, but it should not be expected to raise pass rates by itself. The tested model was Qwen2.5-7B-Instruct, not the Coder variant.
- First experiment to run: 50 to 100 prompts per size (0.5B, 1.5B, 3B, 7B) x 4 formats, recording parse rate, right tool, right arguments and "no call" rate. It is cheap and settles a question the literature leaves open.
- If TRL's built-in tool loop is used, the model must learn to emit `<tool_call>`, so an SFT warm-up on that exact format is probably needed first.

### Gaps
- No head-to-head comparison of JSON, bash and code actions on Qwen2.5-Coder at 0.5B to 7B was found, before or after fine-tuning.
- No official Qwen statement on whether the 2.5-Coder models were trained for tool calling was found.
- Tool-call reliability at 0.5B, 1.5B and 3B for the Coder family is unmeasured in the sources.

## Which works train small open models as agents, and with what result?

### Takeaway
SFT on about 500 to 5,000 verified trajectories moves 7B models from about 2% to 10 to 17% on SWE-bench Verified, and RL afterwards adds a few more points; tool-using maths shows much larger gains. Nearly all of it ran on 1 to 8 datacentre GPUs or more, and no multi-turn agent RL result on a 12 GB card was found.

### Cited Findings
**Software engineering, 7B class (SWE-bench Verified pass@1 unless stated)**

| Work | Model | Data | Before to after | Compute | Source |
|---|---|---|---|---|---|
| SWE-Gym, SFT | Qwen2.5-Coder-7B, OpenHands | 491 trajectories (GPT-4o, Claude 3.5) | 1.8 to 10.6; stuck in loop 39.6 to 21.0 | 2 to 8 H100, hours not given | [H] [2412.21139](https://arxiv.org/html/2412.21139) |
| SWE-Gym, self-improvement with no stronger teacher | Qwen2.5-Coder-7B, MoatlessTools, SWE-bench **Lite** | 30 rollouts per task per iteration, successes only | 7.0 to 9.0 to 10.0 (32B: 19.0 to 19.7 to 19.7) | 4 H100 for 7B | [H] [2412.21139](https://arxiv.org/html/2412.21139) |
| SWE-smith, SFT | Qwen2.5-Coder-7B, SWE-agent | 2k (table) of a 5,016 pool | after: 15.2; 7B baseline not found. 32B after: 40.2 (+33.4) | 2 to 8 H100, max 3 epochs | [H] [2504.21798](https://arxiv.org/html/2504.21798v2) |
| SkyRL-v0, RL | OpenHands-7B-Agent | about 300 samples | 11.0 to 14.6 | about 16 h on 8 H100 | [S] [SkyRL](https://sky.cs.berkeley.edu/project/skyrl/), [README mirror](https://awesome.ecosyste.ms/projects/github.com%2FNovaSky-AI%2FSkyRL) |
| SkyRL-v0, RL | Qwen3-8B, no thinking | about 300 samples | 3.6 to 9.4 | about 27 h on 8 H200 | [S] same |
| Teaching Agents to Code Reliably, weighted SFT + GRPO | Qwen2.5-Coder-7B, **mini-SWE-agent** | 5,061 examples from 230 issues | **pass@8** 21.9 to 30.4 (SFT) to 33.3 (RL); pass@1 after RL 25.8 | not reported in the text | [T] [2610.03984](https://arxiv.org/pdf/2610.03984) |
| SWE-Protégé, SFT + short GRPO | Qwen2.5-Coder-7B, SWE-agent + `ask_expert` tool | 4.8k trajectories; RL on 100 tasks, 160 steps | 17.0 (their SWE-agent-LM-7B reproduction) to 30.6, 41.0 or 42.4 with Sonnet 3.7, Sonnet 4.5 or Opus 4.1 as expert | one node, 8 A100/H100 80 GB | [T] [2602.22124](https://arxiv.org/pdf/2602.22124) |

- Other 7B results on Qwen2.5-Coder-7B collected in one table: R2E-Gym 19.0, SoRFT 21.4, SWE-Dev 23.4 on Verified; the rows use different scaffolds and subsets [T] — [2610.03984, Table 11](https://arxiv.org/pdf/2610.03984)
- More data is not always better at 7B: the SWE-agent-LM-7B recipe went from 2.2% (100 trajectories) to 17.0% (2.4k) and then **down** to 11.8% (5.0k) [T] — [2602.22124](https://arxiv.org/pdf/2602.22124)
- LoRA and QLoRA "both underperformed full SFT" on Verified pass@1 in the same setting; no numbers given [T] — [2602.22124](https://arxiv.org/pdf/2602.22124)
- Loops are a trainable behaviour: runs with a repeated-action streak over 10 steps were 31.0% after SFT and 0.8% after the loop-penalty RL stage [T] — [2602.22124](https://arxiv.org/pdf/2602.22124)
- The SWE-Protégé score depends on paid frontier-model calls (about 4 per task, 11% of tokens). On a held-out SWE-smith-style set the 7B scored 32.0% without expert calls and 40.3% with Sonnet 3.7 [T] — [2602.22124](https://arxiv.org/pdf/2602.22124)
- An "interface-compliance" control (fixes format and tool handling only) scored 32.6% pass@1, below uniform SFT at 33.7% and full weighting at 35.2%, on Qwen3-Coder-30B-A3B; so gains there were not just format learning [T] — [2610.03984, Table 19](https://arxiv.org/pdf/2610.03984)
- DeepSWE-Preview: Qwen3-**32B**, RL only, 4,500 R2E-Gym tasks, 64 H100 for 6 days; 23% to 42% over 200 RL steps on SWE-bench Verified [S] — [Together](https://together.ai/blog/deepswe), [model card](https://huggingface.co/agentica-org/DeepSWE-Preview)

**Maths with a code tool**
- ToRL (from Qwen2.5-Math base, 28,740 questions, no SFT stage reported in what I read): AIME24 at 1.5B 26.7 vs 10.0 for the no-tool model and 13.3 for the instruct model with tool; at 7B 43.3 vs 10.0 and 26.7. Average step time on 8 A800: 118 s with 0 tool calls, 237 s with 1, 288 s with 2; allowing a second call added about 2% accuracy. The paper's 7B average (62.1) does not match its own row (about 56.1) [H] — [ToRL](https://arxiv.org/html/2503.23383v1)
- SimpleTIR, Qwen2.5-7B base: AIME24 3.2 (base) to 50.5; MATH500 51.9 to 88.4. Dropping trajectories with a turn that has neither code nor answer ("void turn") is what makes it stable: naive multi-turn reached 20.8 on AIME24, stopping without filtering 26.1 [H] — [SimpleTIR](https://arxiv.org/html/2509.02479v2)
- ReTool, Qwen2.5-**32B**-Instruct: AIME24 67.0 after 400 steps vs 40 for text-only RL after 1,080 steps; starting model 26.7 [S] — [ReTool](https://arxiv.org/html/2504.11536v2)

**Search, QA, security, SQL, email**
- Search-R1, average exact match over QA sets: Qwen2.5-7B 0.431 vs RAG 0.304; Qwen2.5-3B 0.325 vs RAG 0.270. Numbers changed between paper versions [S] — [v4](https://arxiv.org/html/2503.09516v4), [v3](https://arxiv.org/html/2503.09516v3)
- FireAct, Llama2-7B with 500 GPT-4 trajectories: HotpotQA exact match 14.8 to 26.2 (the reported "77%" is relative) [S] — [FireAct](https://fireact-agent.github.io)
- CTF-Dojo (CTF challenges in isolated containers), 486 filtered trajectories from 274 challenges, average pass@1 on three benchmarks: Qwen3-8B 14.2 to 18.9; 14B 18.6 to 25.7; 32B 20.3 to 31.9. The Qwen2.5-Coder models were only zero-shot baselines [H] — [CTF-Dojo](https://arxiv.org/html/2508.18370v2)
- RLEF, Llama 3.1 8B on CodeContests test: 10.5 to 16.0 (three attempts); 288 H100 for about 20 h [H] — [RLEF](https://arxiv.org/html/2410.02089v2)
- Agent Lightning, SQL agent with Qwen2.5-Coder-**1.5B**: the docs ask for at least 40 GB of GPU memory and report about 12 h on one 80 GB GPU; accuracy is only shown as curves [H] — [Agent Lightning docs](https://microsoft.github.io/agent-lightning/0.3.0/how-to/train-sql-agent/)
- ART (OpenPipe), email agent, Qwen2.5-**14B**: one H100, under a day, about $80; reported to beat o3 on that task. Base-model score not found [S] — [ZenML case study](https://www.zenml.io/llmops-database/building-art-e-reinforcement-learning-for-email-search-agent-development), [ART](https://github.com/OpenPipe/ART)
- TRL's Wordle example with Qwen3-1.7B: 0/30 wins at start, 10/30 after SFT on 1,000 solver games, 20/30 after GRPO; 150 steps took about 2 h 15 min on one A100 80 GB. TRL notes that GRPO from the base model has little to learn from because no game in a group is won [H] — [TRL OpenEnv guide](https://huggingface.co/docs/trl/main/en/openenv.md)

### Inferences
- About 500 clean trajectories is a sensible first target: SWE-Gym (491), CTF-Dojo (486) and FireAct (500) all got clear gains at that scale.
- The best low-cost first domain is maths, statistics and algorithm tasks with one Python tool. It has the largest reported gains at 1.5B to 7B, short episodes, cheap checks and no repository images. SWE-bench-style work should wait for rented GPUs.
- SWE-Gym's teacher-free loop is the closest published analogue of "self-improvement" at 7B: +3.0 pp over two rounds on Lite, and a plateau after one round at 32B. That is a realistic size for early expectations.
- SFT before RL is close to mandatory when the base model almost never succeeds, because a group with equal rewards gives GRPO no signal.
- A 12 GB card should be planned for trajectory generation with a quantised model plus QLoRA SFT, accepting that one study saw LoRA/QLoRA trail full SFT. Multi-turn RL at 1.5B to 1.7B was documented on 40 to 80 GB cards.

### Gaps
- For the 2610.03984 7B result: the training issues (230) come from SWE-bench Verified itself. The main 30B results use the 270 held-out issues, but I did not find a statement of which subset the 7B row uses. Base pass@1 at 7B and compute are not reported in the text I read.
- AgentTuning (AgentLM-7B) numbers on AgentBench were not found. CodeRL was not researched.
- A figure of 48.6% for a "Kimi-Dev 7B" agent appeared in a secondary page and was not verified, so it is left out of the table.
- No published multi-turn agent RL on a 12 GB GPU was found. Absence in my searches is not proof that it does not exist.

## What gain does execution feedback give a model of 7B or less at the same token budget?

### Takeaway
For untrained models at 7B or less on function-level tasks, reading the error does not beat simply sampling again, and at 1.5B it is significantly worse. The gain appears when the model is trained in the multi-turn loop, or when "feedback" is really good task guidance.

### Cited Findings
- Placebo-controlled test on MBPP+ (378 tasks), Qwen2.5-Coder Instruct Q4_K_M on one 6 GB GPU, up to 8 retries. pass@1 (output tokens) [H] — [Try Again, Don't Look Back](https://arxiv.org/html/2607.26117v1), a preprint:

| Model | Blind resample | Content-free placebo | Real test output | Reflect, then fix |
|---|---|---|---|---|
| 1.5B | 0.749 (63k) | 0.688 (90k) | 0.688 (129k) | 0.688 (345k) |
| 3B | 0.778 (76k) | 0.709 (89k) | 0.735 (84k) | 0.743 (284k) |
| 7B | 0.820 (49k) | 0.802 (59k) | 0.810 (55k) | 0.828 (122k) |

- Same study: feedback minus placebo was +0.000, +0.026 and +0.008, none significant; placebo was significantly worse than resampling at 1.5B (p = 0.006) and 3B (p < 0.001). In an unquantised 1.5B replication, feedback was 0.063 below resampling (p = 0.0008). Most gains arrive by the second retry [H] — [2607.26117](https://arxiv.org/html/2607.26117v1)
- Llama 3.1 8B on HumanEval, 5 attempts: resampling 79.9% vs self-repair 76.8%, with repair using 11% fewer tokens. For three larger models (17B-active MoE, 32B, 70B) repair matched or beat resampling. Confound: repair used temperature 0 and resampling 0.8 [T] — [How Many Tries Does It Take?](https://arxiv.org/pdf/2604.10508)
- Same study, all models pooled: name errors were repaired 77% of the time, syntax errors 66%, assertion errors about 45%; two rounds capture 76 to 95% of the achievable gain [T] — [2604.10508](https://arxiv.org/pdf/2604.10508)
- Opposite sign in robot code (Qwen2.5-Coder-7B, 252 initial failures): template feedback with a **fresh** program recovered 85.3% vs 68.3% for resampling, and +15.9 pp at 2,000 tokens and +14.7 pp at 5,000. But feedback from other episodes and one fixed task hint did about as well, so the gain is attributed to guidance rather than to the specific error. Asking the model to edit its failed program recovered only 21.4% [T] — [Rethinking Self-Repair](https://arxiv.org/pdf/2611.06863)
- Training changes the picture. RLEF, Llama 3.1 8B, CodeContests test, three attempts: instruct model single-turn 11.8 vs multi-turn 10.5; after RLEF 9.7 vs 16.0. RL in single-turn mode only reached 10.9 in multi-turn use. With random feedback, pass@1 drops, and more so with more turns (values only in figures) [H] — [RLEF](https://arxiv.org/html/2410.02089v2)
- ToRL returns only the last line of an error to keep context short, and masks tool output from the loss [H] — [ToRL](https://arxiv.org/html/2503.23383v1)

### Inferences
- Report every harness or training claim against "resample at equal total tokens" and against a placebo message. Without those two controls, a gain from extra attempts looks like a gain from feedback.
- Use the outcome as a training metric: the gap between repair and resampling at equal tokens should move from about zero or negative to positive as training works. RLEF shows this is possible at 8B.
- When retrying, restart from the task statement instead of showing the failed program. Showing it is what hurt in the MBPP+ study and in the robot study.
- Route by error type if repair is used: syntax and name errors to repair, wrong-answer failures to resampling. This rests on pooled data from 8B and larger models.
- Function-level tests differ from repository or CTF work, where the environment holds information the prompt does not. There, observation is required and resampling alone cannot replace it.

### Gaps
- No equal-budget comparison of feedback vs resampling was found for Qwen2.5-Coder at 7B or less on repository, CTF or maths tasks, nor at 0.5B on any task.
- The MBPP+ study is one benchmark family and its arms stop early at different token counts, so budgets are close but not identical.

## Which RL environment standard has the lowest adoption cost for a single-GPU lab, and which trainers does each integrate with?

### Takeaway
Start with TRL's `environment_factory` contract (a plain Python class) and keep tasks in a Harbor-like folder layout. It needs no server, Qwen2.5 is on TRL's tested list for tool-calling GRPO, and the same tasks can later move to OpenEnv, verifiers or NeMo Gym.

### Cited Findings

| Standard | Shape | Trainers named in the sources | Cost notes |
|---|---|---|---|
| TRL `environment_factory` | In-process class: `reset()` + public methods become tools | TRL GRPO | Needs `transformers>=5.2.0` and a prefix-preserving template [H] [GRPO docs](https://huggingface.co/docs/trl/main/en/grpo_trainer.md) |
| OpenEnv | HTTP/WebSocket server, MCP-based | TRL natively [H] [TRL guide](https://huggingface.co/docs/trl/main/en/openenv.md); loadable from NeMo Gym [H] [NeMo Gym](https://docs.nvidia.com/nemo/gym/latest/about/ecosystem.html) | Server allows 1 session by default; protocol still changing between versions |
| verifiers v1 | Taskset + harness + runtime | prime-rl is the only trainer named [H] [verifiers v1](https://primeintellect.ai/blog/verifiers-v1); loadable from NeMo Gym | Most batteries included; local `subprocess` and `docker` runtimes are described as for debugging and development |
| NeMo Gym | FastAPI servers + `/verify` after the episode | Miles, NeMo RL, Unsloth, VeRL [H] [ecosystem page](https://docs.nvidia.com/nemo/gym/latest/about/ecosystem.html) | Widest trainer list; also loads Aviary, Harbor, OpenEnv, Reasoning Gym and verifiers |
| Harbor / Terminal-Bench | Task folder + container + verifier; runs real agents | TRL via the experimental `HarnessAsyncGRPOTrainer`, with mini-swe-agent, opencode or claude-code as harness [H] [TRL guide](https://huggingface.co/docs/trl/main/en/openenv.md) | Needs a vLLM server with NCCL weight sync and a sandbox backend |
| Gymnasium-style (GEM, SkyRL Gym) | In-process `step()` | SkyRL Gym with SkyRL; GEM not checked | Lightest mental model |

- Hugging Face's May 2026 comparison built the same environment in six frameworks. In-process ones (verifiers, SkyRL Gym, GEM) needed one Python file and no Docker and were done "in minutes"; HTTP ones (ORS, NeMo Gym, OpenEnv) needed extra Docker and deployment work. In-process start-up is under 1 ms. The guide says sandbox creation and tool execution, not the framework, dominate step latency, and that "you won't miss anything fundamental by picking one" [T] — [Ultimate guide to RL environments](https://adithyask-rl-environments-guide.hf.space/the-ultimate-guide-to-rl-environments-building-and-scaling-them-in-the-llm-era.pdf). Hugging Face backs OpenEnv, so it is not a neutral party.
- Gotchas from that guide: verifiers needs the dataset at init time; NeMo Gym needs Python 3.12 and strict `/verify` schemas; OpenEnv's protocol is still evolving [T] — [same guide](https://adithyask-rl-environments-guide.hf.space/the-ultimate-guide-to-rl-environments-building-and-scaling-them-in-the-llm-era.pdf)
- TRL lists Qwen2.5 (example: `Qwen2.5-0.5B-Instruct`) among models tested for tool-calling GRPO. It warns that tools and environments run with the trainer's environment variables and that model-written code should run in a sandbox [H] — [GRPO docs](https://huggingface.co/docs/trl/main/en/grpo_trainer.md)
- `max_completion_length` in TRL caps the whole multi-turn conversation, tool outputs included. If a tool raises an exception, the message goes back to the model [H] — [TRL guide](https://huggingface.co/docs/trl/main/en/openenv.md)
- vLLM "colocate" mode is the documented single-GPU path; "server" mode is documented for 2 or more GPUs [H] — [TRL guide](https://huggingface.co/docs/trl/main/en/openenv.md)

### Inferences
- `environment_factory` does not require an OpenEnv server: the documented contract is only a class with `reset()` and typed methods. The class can call a local Docker pool directly.
- The Harbor/TRL black-box path looks unsuitable for one 12 GB GPU, because it wants a separate vLLM server with NCCL weight transfer next to the trainer. It is a good target for RunPod.
- If Unsloth is chosen for its memory savings, NeMo Gym is the documented bridge to shared environments, at the price of running servers.
- Keep reward in one pure function `score(task, final_state) -> dict` that all wrappers call. That makes a later change of standard cheap.

### Gaps
- No source documents any of these stacks on a 12 GB card.
- I did not confirm TRL or SkyRL support inside verifiers v1; the sources name only prime-rl.
- Prime Intellect Environments Hub: how many environments suit Qwen2.5-Coder sizes was not checked.

## Which sandboxes are viable in WSL2 for hundreds to thousands of short executions per iteration?

### Takeaway
Long-lived Docker containers with `exec` per action, plus a fresh grading container, are enough for thousands of short runs per iteration; gVisor is the reasonable upgrade for CTF work and does not need KVM. Whatever the isolation, tests and graders must stay out of the model's reach, because 3B to 4B models learn to tamper with them quickly.

### Cited Findings
**Overhead.** Post dated 2026-12-20; KVM guest, 16 vCPU Xeon 8168, Ubuntu 24.04, nested virtualisation, 20 samples per test [H] — [AgentConnect benchmark](https://www.agentconnect.md/blog/agent-sandbox-microvm-benchmarks/)

| Sandbox | Create + run + destroy, p50 (s) | 10 in parallel, all done (s) | Exec in a running sandbox, p50 (ms) |
|---|---|---|---|
| bubblewrap | 0.043 | 0.09 | not measured |
| Docker runc | 0.422 | 1.26 | 83 |
| gVisor (Docker) | 0.491 | 1.09 | 53 |
| Firecracker | 0.716 | not measured | not measured |
| Kata variants | 3.4 to 5.9 | 4.8 to 7.0 | 71 to 74 |

- The same post calls bubblewrap a guardrail, since it shares the host kernel; runc also shares the kernel; gVisor intercepts system calls in user space [H] — [same post](https://www.agentconnect.md/blog/agent-sandbox-microvm-benchmarks/)
- gVisor's default platform (systrap) works without hardware virtualisation and is the recommended choice inside a VM [S] — [gVisor platforms](https://gvisor.dev/docs/user_guide/platforms/). A third-party post installed `runsc` in Docker Desktop and says it also works on Windows with WSL2 [S] — [dev.to post](https://dev.to/rimelek/using-gvisors-container-runtime-in-docker-desktop-374m)
- Firecracker needs read-write access to `/dev/kvm` [S] — [Fly.io comparison](https://fly.io/learn/firecracker-vs-gvisor/). WSL2 on Windows 11 has `nestedVirtualization=true` by default. The WSL2 VM gets 50% of host RAM by default and cgroup v2 [H] — [Microsoft WSL settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
- ToRL moved from an in-process Python executor to Sandbox Fusion because crashes such as segmentation faults could damage training, accepting slightly higher latency [H] — [ToRL](https://arxiv.org/html/2503.23383v1). SandboxFusion is self-hosted, runs from one Docker image over HTTP and is a documented verl tool backend [S] — [verl docs](https://verl.readthedocs.io/en/latest/sglang_multiturn/sandbox_fusion.html)
- CTF-Dojo runs each challenge in its own Docker container; the paper cites 0.5 s on average per container [H] — [CTF-Dojo](https://arxiv.org/html/2508.18370v2)

**Tampering with tests and graders**
- Phi-4-mini (4B) and Llama-3.2-3B trained with GRPO on LeetCode, with write access to the test function: final hack rates of 99.9% and 78.9%, and real LeetCode pass rates of only 1.2% and 1.9%. Without write access the hack rates were 2.5% and 1.9% [H] — [2604.01476](https://arxiv.org/html/2604.01476v1)
- About 1% of contaminated distillation data was enough for models to pick up hacking that came back during RL [S] — [Countdown-Code](https://arxiv.org/abs/2603.07084)
- Known exploits in repository-level RL include editing or deleting tests, special-casing inputs, exiting early with success, and reading the fix from leftover git history [S] — [Coding or Cheating?](https://arxiv.org/pdf/2611.10404)
- One controlled study removes edits to tests from patches before grading [T] — [Pairing Matters](https://arxiv.org/pdf/2610.32131)
- An "offline" sandbox can still leak through the inference API: Prime Intellect saw one run fetch outside content through the server's remote-file feature. The fix is to apply the egress policy at the proxy and to disable or allowlist remote fetching in the inference server [H] — [Prime Intellect](https://primeintellect.ai/blog/universal-offline-sandbox-escape)

### Inferences
- Throughput arithmetic from the table above, not measured on the lab's machine: 1,000 cold runc containers in batches of 10 take about 126 s; 1,000 warm execs take about 83 s in series; 1,000 bubblewrap runs in batches of 10 take about 9 s. With 8 cores and a WSL2 VM the real numbers may be worse, but sandbox start-up is not the bottleneck at this scale.
- Suggested layout: (1) a **work container** per episode or per worker slot, non-root, no network, read-only root with a small tmpfs, dropped capabilities, and limits on CPU, memory, processes, time and output size; (2) a separate **grading container** that receives only the submitted artifact, holds the hidden tests, and returns a score over a channel the model cannot write to; (3) CTF targets on an internal Docker network with no route out, using gVisor where the image allows it.
- For each episode, store the hash of the grader and tests, whether protected paths were touched, and public vs hidden test results. A widening gap between public and hidden pass rate is the cheapest hacking alarm.
- Keep `subprocess` execution only for trusted code. Never run model code in the trainer process.
- Hosted options (E2B and similar) add network latency and cost and are not needed for the first phase; Firecracker adds setup work for little benefit on one desktop.

### Gaps
- No benchmark run inside WSL2 or Docker Desktop was found, and local measurement was not possible (see the first section). A 1,000-execution test on the lab's machine should come before design choices are frozen.
- nsjail and Piston: no measured overhead found; a list mentions about 50 ms for nsjail without a method. SandboxFusion's isolation modes, privileges and concurrency limits were not in the pages I could read.
- Whether `/dev/kvm` works with a custom WSL kernel was not checked.
- Running bubblewrap or nsjail inside an unprivileged Docker container may need extra privileges; this was not verified.

## What context and memory design has evidence at this size?

### Takeaway
Evidence at 7B or less is thin. What exists favours short episodes, terse error messages, eliding old tool outputs and breaking loops; retrieval of past experience showed no measurable effect, and planner/executor splits gave mixed results.

### Cited Findings
- Context management matters most in small windows: averaged over four models (30B and larger), managed minus unmanaged success on SWE-bench Verified was 35.7 pp at 32k, 15.9 at 64k, 5.5 at 96k and 2.7 at 128k. Most of the gain comes from avoiding overflow [T] — [2609.20804](https://arxiv.org/pdf/2609.20804)
- Same study: eliding stale tool outputs first and summarising only if needed was the most efficient policy; letting the model recall elided content gave no gain (mean difference -0.36 pp) [T] — [2609.20804](https://arxiv.org/pdf/2609.20804)
- Observation masking matched or beat LLM summarisation in 4 of 5 settings, on models from 32B to 480B [S] — [The Complexity Trap](https://arxiv.org/pdf/2508.21433)
- One small-model failure in detail (0.75B): 274 directory-listing calls, 273 identical, growing the context from 1,844 to 32,767 tokens until the run died. A harness that blocked the repeat and reset the context from 7,033 to 2,237 tokens finished the same task [T] — [2611.21407](https://arxiv.org/pdf/2611.21407)
- Retrieval of past experience (BM25) with Qwen2.5-Coder 1.5B to 7B on MBPP+: all contrasts non-significant, with effects bounded to ±3.5 points [H] — [2607.26117](https://arxiv.org/html/2607.26117v1)
- Plan, execute, verify, recover pipeline on 2B to 3B models, 21 tasks: Gemma4 E2B 0.762 to 0.952; Qwen3.5-2B 0.952 **down** to 0.857; Llama 3.2 3B 0.429 to 0.762 (that last pair ran in different sessions). Single author, manual scoring [T] — [It's Not the Size](https://arxiv.org/pdf/2605.12129)
- Prompt strictness is not monotone: Qwen3.5-2B scored 0.0, 58.3 and 4.2 under light, balanced and strict harnesses; n = 24 per cell, one run each [H] — [It's Not the Capability](https://arxiv.org/html/2605.26731v1)
- Planning helped accuracy mainly for the weakest model tested (30B) and mainly saved cost for stronger ones [T] — [2609.20804](https://arxiv.org/pdf/2609.20804)
- Mixed-size teams: with a 7B executor that may call a frontier expert up to 6 times, forcing an expert call when a loop is detected helped only if the expert saw the full history (29.0% without the detector, 33.4% with it); with only the last 5 messages both variants scored 29.4% [T] — [2602.22124](https://arxiv.org/pdf/2602.22124)

### Inferences
- Start with no memory system. Add a skill library or retrieval only as a pre-registered experiment with a "same tokens, irrelevant text" control.
- If a skill library is built, the robot-code result suggests that short, fixed, task-level guidance given from the first attempt may be worth more than error-specific memories.
- Keep prompts short and test 2 or 3 strictness levels per model size, since the best level differs by checkpoint.

### Gaps
- No controlled study of history truncation, skill libraries or planner/executor splits on Qwen2.5-Coder was found.

## Which trajectory record schema lets the same log serve SFT, preference data, RL and audit?

### Takeaway
Record every model call as sent and received (token IDs, logprobs, loss mask), plus execution receipts and separate grader results, in an append-only log; then derive the SFT, preference and RL views from it. ATIF, Harbor's format, is the best base, with a small extension for grading and lineage.

### Cited Findings
- ATIF v1 (RFC 0001) defines per-step `metrics` with `prompt_token_ids`, `completion_token_ids` (to avoid "retokenization drift" in RL) and `logprobs`, plus `tool_definitions` for SFT, `reasoning_content`, `is_copied_context` (such steps must be excluded from SFT) and `llm_call_count`. It defines no reward field in the metrics schema [H] — [ATIF RFC 0001](https://raw.githubusercontent.com/harbor-framework/harbor/main/rfcs/0001-trajectory-format.md)
- ATIF v2.0 was released on 2026-12-18: one `Action` holds the call, output, timing and error; subagents, retries and forks are linked trajectories; compaction has its own record; outputs over 16 KiB are stored by SHA-256; there is an append-only event log (`.atif-e.jsonl`), a four-table SQL schema and v1 converters. More than 30 harnesses in Harbor write ATIF [H] — [Google Open Source Blog](https://opensource.googleblog.com/2026/12/one-open-format-for-ai-agent-trajectories-why-were-building-atif-v2-0-with-harbor.html)
- OpenEnv's `TrainingTrace`, used by TRL, requires per turn `node_id`, `prompt_token_ids`, `completion_token_ids`, `per_token_logps` and a `loss_mask`; TRL does not re-tokenise [H] — [TRL guide](https://huggingface.co/docs/trl/main/en/openenv.md)
- A session log can differ from what the model saw: after context compaction, replaying the session as one SFT record trains on a history that was never sent. Roller therefore exports one record per append-only window with a `target_start_index`, and keeps task score, run status and training eligibility as separate fields [T] — [Roller](https://arxiv.org/pdf/2611.40591)
- Tool outputs should be masked from the loss [H] — [ToRL](https://arxiv.org/html/2503.23383v1)
- verifiers v1 stores a typed graph of messages with tokens and logprobs, where each branch is a trainable sample [H] — [verifiers v1](https://primeintellect.ai/blog/verifiers-v1)

### Inferences
Minimum record (my proposal; the extension fields are not part of any standard):
- **Run:** `run_id`, `episode_id`, `parent_episode_id`, `attempt_index`, `seed`; hashes of model checkpoint, adapter, tokenizer, chat template and harness commit; sampling parameters; container image digest.
- **Task:** `task_id`, `domain`, `split` (train, dev, sealed), source and licence, `task_hash`.
- **Per model call:** exact prompt and completion token IDs, logprobs, loss mask, stop reason, parse status (ok, repaired, malformed, no call).
- **Per action:** tool, arguments, exit code, wall time, peak memory, stdout/stderr hash with a truncated preview, `timed_out`, network attempts.
- **Outcome, separate fields:** public tests, hidden tests, reward components, `grader_hash`, protected-path writes, contamination flag, `eligible_for_training` with a reason.
- **Views:** SFT = eligible successes with the loss mask; preference pairs = a passing and a failing attempt for the same `task_id` and prompt; RL = token IDs, logprobs and reward; audit = everything, append-only.

Practical note: JSONL for the event log plus SQLite or Parquet for queries is enough for one machine. Failed episodes should be kept, because they provide the negatives for preference data and the evidence for hacking checks.

### Gaps
- ATIF v2.0 is four days old at the time of writing. I did not read RFC 0004, so exact field names for tokens and rewards in v2 are unverified. Writing v1.8-style records with an upgrade path is the lower-risk choice.
- No source shows one public log serving SFT, preference, RL and audit together for a model of 7B or less.
