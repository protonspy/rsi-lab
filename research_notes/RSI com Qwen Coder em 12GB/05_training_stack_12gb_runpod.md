# Training and inference stack for Qwen2.5-Coder on one RTX 3060 12GB, with a path to Runpod

All versions, prices and issue states were read on **2026-12-22**. Labels used throughout:
**[measured]** = somebody ran it and published the number; **[vendor]** = claimed by the tool's author without a full log; **[estimate]** = arithmetic done here, not a measurement. Nothing was installed or benchmarked on the lab's machine; only read-only lookups were run.

## 1. Qwen2.5-Coder family facts

### Takeaway
Six sizes (0.5B to 32B). All are Apache-2.0 **except the 3B, which is under the non-commercial Qwen Research License**. For anything that might become a product, use 1.5B or 7B and skip the 3B. The family's tool-call output does not reliably follow its own chat template, which matters for an agentic loop.

### Cited Findings

| Size | Params (safetensors) | Licence | Context (card) | HumanEval / HE+ base | HumanEval / HE+ instruct | MBPP+ instruct | BigCodeBench Full instruct | LiveCodeBench instruct |
|---|---|---|---|---|---|---|---|---|
| 0.5B | 494,032,768 | Apache-2.0 | 32,768 | 28.0 / 23.8 | 61.6 / 57.3 | 43.7 | 11.1 | 2.0 |
| 1.5B | 1,543,714,304 | Apache-2.0 | 32,768 | 43.9 / 36.6 | 70.7 / 66.5 | 59.4 | 32.5 | 6.1 |
| 3B | 3,085,938,688 | **qwen-research** | 32,768 | 52.4 / 42.7 | 84.1 / 80.5 | 62.4 | 35.8 | 10.8 |
| 7B | 7,615,616,512 | Apache-2.0 | 131,072 | 61.6 / 53.0 | 88.4 / 84.1 | 71.7 | 41.0 | 18.2 |
| 14B | 14,770,033,664 | Apache-2.0 | 131,072 | 64.0 / 57.9 | 89.6 / 87.2 | 72.8 | 48.4 | 23.4 |
| 32B | 32,763,876,352 | Apache-2.0 | not re-read | 65.9 / 60.4 | 92.7 / 87.2 | 75.1 | 49.6 | 31.4 |

- Params and licence come from the Hugging Face API/model cards — [example: 7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct), [3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct). Scores come from Tables 5 and 16 of the [technical report](https://arxiv.org/html/2409.12186v3).
- 3B licence: use is granted "FOR NON-COMMERCIAL PURPOSES ONLY", and commercial use needs a separate licence. "Non-Commercial" is defined as "for research or evaluation purposes only". If the materials **or their outputs** are used to train a model that is distributed, the documentation must display "Built with Qwen" or "Improved using Qwen" — [3B LICENSE](https://huggingface.co/Qwen/Qwen2.5-Coder-3B/blob/main/LICENSE)
- 7B and 14B ship with `config.json` set to 32,768 tokens; going past that needs a YaRN `rope_scaling` entry — [7B-Instruct card](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
- Chat template: ChatML (`<|im_start|>role ... <|im_end|>`), a default system prompt "You are Qwen, created by Alibaba Cloud. You are a helpful assistant.", and tool calls requested as JSON inside `<tool_call></tool_call>` — [tokenizer_config.json](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/raw/main/tokenizer_config.json)
- FIM tokens: `<|fim_prefix|>` 151659, `<|fim_middle|>` 151660, `<|fim_suffix|>` 151661, `<|fim_pad|>` 151662, plus `<|repo_name|>` 151663 and `<|file_sep|>` 151664 — [technical report, Table 2](https://arxiv.org/html/2409.12186v3)
- Tool-call quirk: a community project reports that Qwen2.5-Coder emits calls in `<tools>` tags or fenced JSON instead of `<tool_call>`, so vLLM's `hermes` parser returns an empty `tool_calls` array — [hanXen/vllm-qwen2.5-coder-tool-parser](https://github.com/hanXen/vllm-qwen2.5-coder-tool-parser). A separate report describes the same symptom through Ollama with the 14B — [hermes-agent #5867](https://github.com/NousResearch/hermes-agent/issues/5867)
- Checkpoint sizes on disk: bnb-4bit 0.46 / 1.14 / 2.05 / 5.55 GB for 0.5B / 1.5B / 3B / 7B ([unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit](https://huggingface.co/unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit) and siblings); official AWQ 1.61 / 2.69 / 5.57 GB for 1.5B / 3B / 7B ([Qwen/Qwen2.5-Coder-7B-Instruct-AWQ](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-AWQ) and siblings)

**Informational: newer small models (the lab chose Qwen2.5-Coder; this does not change that)**
- There is no small official Qwen "Coder" after Qwen2.5-Coder. The later Coder releases are Qwen3-Coder-30B-A3B (30.5B params) and Qwen3-Coder-Next (79.7B) — [Qwen3-Coder-30B card](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct), [Coder-Next card](https://huggingface.co/Qwen/Qwen3-Coder-Next). An independent tester also states there is no 3.5, 3.6 or 3.8 Coder — [InsiderLLM PDF, 2026-11-17](https://insiderllm.com/pdfs/qwen-coder-measured-rtx-3090-3060.pdf)
- General Qwen3.5 small models exist, all Apache-2.0, released February 2026: 0.8B, 2B, 4B, 9B. Qwen reports LiveCodeBench v6 of 65.6 (9B) and 55.8 (4B) — [Qwen3.5-9B card](https://huggingface.co/Qwen/Qwen3.5-9B)
- Unsloth lists bf16 LoRA VRAM of 3 GB (0.8B), 5 GB (2B), 10 GB (4B), 22 GB (9B) [vendor], and **recommends against 4-bit QLoRA on Qwen3.5** — [Unsloth Qwen3.5 fine-tune](https://unsloth.ai/docs/models/qwen3.5/fine-tune.md). Unsloth GRPO on Qwen3.5 needs `fast_inference=False`, i.e. without its vLLM path — [Unsloth RL guide](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide.md)
- JetBrains Mellum2.1 (12B MoE, 2.5B active, Apache-2.0, October 2026) — [JetBrains blog](https://blog.jetbrains.com/ai/2026/10/mellum2-1-gets-to-work-a-fast-open-model-for-coding-agents/). JetBrains' own table gives 82.0 on LiveCodeBench v6 against 75.4 for Qwen3.5-9B; Qwen's card says 65.6 for that same model, so results depend heavily on the harness (figures from a search summary of [MarkTechPost](https://www.marktechpost.com/2026/10/08/jetbrains-releases-mellum2-1-a-12b-moe-open-model-for-coding-agents/); not checked against the original table)
- Measured on an RTX 3060 with llama.cpp: Qwen3-Coder-30B-A3B at Q4 with 30 layers of experts in system RAM decodes at 28.8 / 26.2 / 23.3 tok/s for 4K / 16K / 32K prompts [measured] — [InsiderLLM PDF](https://insiderllm.com/pdfs/qwen-coder-measured-rtx-3090-3060.pdf)

### Inferences
- The Qwen2.5-Coder report's LiveCodeBench column and the 2026 "v6" numbers use different releases and modes (non-thinking versus thinking). They indicate a large generational gap but must not be subtracted from each other.
- If the family is ever reopened, Qwen3.5-2B or 4B in bf16 LoRA is the natural control arm. It would test whether the self-improvement loop beats simply using a newer base model.
- Handle the tool-call quirk inside the harness: accept `<tool_call>`, `<tools>` and fenced JSON, and reward the canonical form. Do not assume the `hermes` parser works.

### Gaps
- No independent head-to-head of Qwen2.5-Coder-7B against Qwen3.5-4B on the same harness was found.
- Whether the tool-call quirk affects the 1.5B and 0.5B equally was not verified.

## 2. Memory: what fits in 12GB (about 11GB usable)

### Takeaway
There is one solid measured report on the exact card: Qwen3-4B with 4,096-token packed rows runs as QLoRA at 4.9 to 7.7 GiB peak and as bf16 LoRA at 9.95 GiB. So 7B is QLoRA-only, up to 3B can use 16-bit LoRA, and full fine-tuning is realistic only at 0.5B. **No measured GRPO run on a 12GB card was found for any size.**

### Cited Findings

**Measured on an RTX 3060 12GB that also drives a desktop (~1 GB)** — [whitecircle/halo #255, 2026-11-28](https://github.com/whitecircle/halo/issues/255), raw logs in [davidghatley/halo-3060](https://github.com/davidghatley/halo-3060). One run per case. Model Qwen3-4B-Instruct-2507 (4.02B params), rank 64, 4,096-token packed rows, Flash Attention 2:

| Case | Result | tokens/s | Peak allocated |
|---|---|---:|---:|
| QLoRA, batch 4 x accumulation 4 | ran | 739 | 7.69 GiB |
| QLoRA + fused linear cross-entropy (Liger) | ran | 743 | **4.92 GiB** |
| LoRA bf16, batch 4 | OOM | | |
| LoRA bf16, batch 1 x accumulation 16 | OOM (loss upcasts logits, needs 2.32 GiB more) | | |
| LoRA bf16, batch 1 x accumulation 16 + fused loss | ran | 775 | 9.95 GiB |

- In the same report the per-step loss on the 3060 matched an H100 reference within 0.001 to 0.002 [measured].
- RTX 4060 8GB, Qwen2.5-1.5B-Instruct QLoRA: 500 tok/s and 6,234 MB peak (batch 1, sequence 512, fp16); 628 tok/s and 8,062 MB (batch 2, sequence 2,048, fp16); 360 tok/s and 7,949 MB (batch 2, bf16) [measured, plain bitsandbytes stack] — [arXiv 2509.12229](https://arxiv.org/html/2509.12229v1)
- Unsloth minimums [vendor, "absolute minimum"]: 3B needs 3.5 GB QLoRA / 8 GB LoRA; 7B needs 5 GB QLoRA / **19 GB LoRA**; 14B needs 8.5 GB QLoRA / 33 GB LoRA — [Unsloth requirements](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements.md)
- Unsloth context limit for an 8B QLoRA (rank 32, batch 1) on 12 GB: 21,848 tokens, against 932 for Hugging Face + FA2 [vendor] — [Unsloth benchmarks](https://unsloth.ai/docs/basics/unsloth-benchmarks.md)

**GRPO memory**
- Unsloth says 5 GB VRAM is enough for GRPO on models up to 1.5B, and that QLoRA GRPO needs roughly "model parameters = GB of VRAM" with more for longer context [vendor] — [Unsloth RL guide](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide.md)
- Closest measured GRPO run, on a 16GB T4: Qwen3-4B, 2 generations. With Standby at 0.7 utilisation it peaked at 13 GiB, "most of the time around 10-11GB", 29 steps in 40 minutes. Without Standby at 0.8 or 0.9 it ran out of memory [measured by vendor] — [Unsloth memory-efficient RL](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/memory-efficient-rl.md)
- Unsloth shares one copy of the weights between trainer and vLLM; Standby then reuses the KV-cache space for training — [same page](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/memory-efficient-rl.md)
- **TRL does not share weights.** In colocate mode it starts vLLM from `model.name_or_path` and the code comments say "vLLM holds the model unquantized, so bitsandbytes 4-bit weights are sent dequantized" — [TRL v1.20.0 vllm_generation.py](https://github.com/huggingface/trl/blob/v1.20.0/trl/generation/vllm_generation.py)
- QLoRA + vLLM weight sync was broken in TRL 0.28 to 1.18 (packed 4-bit storage was sent to vLLM); TRL 1.19 and later send dequantized merges — [Unsloth test documenting it](https://github.com/unslothai/unsloth/blob/main/tests/test_vllm_generation_quantized_sync_refused.py)

### Inferences

Arithmetic inputs [estimate]: bf16 weights = params x 2 bytes, so 0.99 / 3.09 / 6.17 / 15.2 GB for 0.5B / 1.5B / 3B / 7B. KV cache per token = layers x 2 x KV heads x head size x 2 bytes, so 12.3 / 28.7 / 36.9 / 57.3 KB. A pool of 32 sequences x 2,048 tokens therefore needs 0.8 / 1.9 / 2.4 / 3.8 GB.

| Size | QLoRA SFT | LoRA bf16 SFT | Full fine-tune | GRPO, TRL colocate + sleep | GRPO, Unsloth shared weights |
|---|---|---|---|---|---|
| 0.5B | fits | fits | fits (0.494B x 16 bytes = 7.9 GB for fp32 weights, gradients and Adam, before activations) | fits | fits |
| 1.5B | fits | fits | borderline: 9.3 GB with bf16 weights, bf16 gradients and 8-bit Adam before activations | fits: 3.1 + 3.1 + 1.9 = 8.1 GB before activations and CUDA contexts | fits |
| 3B | fits | fits with batch 1, checkpointing and fused loss (4B measured at 9.95 GiB) | no | very tight: 2.05 + 6.17 + 2.4 = 10.6 GB. Needs about 8 sequences in flight | should fit |
| 7B | fits, 2K to 4K tokens | **no** | **no** | **no**: the unquantized vLLM copy alone is 15.2 GB | plausible but unproven: 5.55 GB shared weights leaves about 4 to 5 GB for KV or activations |
| 14B | borderline, not useful for a loop | no | no | no | no |

All cells are estimates unless they cite a measurement above. Starting points for GRPO, to be tuned by a 10-step smoke test: 1.5B with 8 generations and 1,024 completion tokens; 3B with 4 to 8 generations and 512 to 1,024; 7B with 4 generations and 512.

- Always enable the fused linear cross-entropy (Liger): on this exact card it cut QLoRA peak memory by 36% at the same speed and loss.
- Generation and training in **separate processes** (generate, exit, train, exit) removes the sharing problem entirely. This is the most robust design for 7B on 12GB.

### Gaps
- No published peak-memory or step-time log for GRPO on any 12GB card, and none for Qwen2.5-Coder specifically. This must be the first local experiment.
- No measured full fine-tune of the 1.5B on 12GB was found.

## 3. Libraries

### Takeaway
Use the **TRL API** as the single code surface, and load models through **Unsloth** when a 3B or 7B must do GRPO on 12GB. The same script then runs unchanged on one Runpod GPU, and with `torchrun` on several. verl, SkyRL, prime-rl and OpenRLHF are the options for multi-GPU agentic RL later, not for the 3060.

### Cited Findings

| Library | Version (date) | One GPU | Multi-turn / tools RL | Windows | Notes |
|---|---|---|---|---|---|
| [Unsloth](https://github.com/unslothai/unsloth) | 2026.12.14 (2026-12-21) | yes, its main target | through TRL's trainer | native for SFT; [Linux/WSL also supported](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements.md) | near-daily releases, so pin it |
| [TRL](https://github.com/huggingface/trl/releases/tag/v1.20.0) | 1.20.0 (2026-12-09) | yes, [colocate mode](https://huggingface.co/docs/trl/grpo_trainer) is the default | yes: `tools=` and `environment_factory=` | needs WSL2 for vLLM | 1.x, monthly releases |
| [verl](https://github.com/verl-project/verl) | 0.10.0 (2026-12-03) | possible | yes, agent loop | [Linux only](https://github.com/verl-project/verl/blob/v0.10.0/docs/start/install.rst) | 24.6k stars; V0 trainer removed in 2026-11 |
| [OpenRLHF](https://github.com/OpenRLHF/OpenRLHF) | 0.12.0 (2026-11-27) | hybrid engine with vLLM and DeepSpeed sleep | yes, multi-turn agents | not stated | supports LoRA and `load_in_4bit`; README template targets 8x A100 |
| [prime-rl](https://github.com/PrimeIntellect-ai/prime-rl) | 0.13.0 (2026-12-21) | ["supported for debugging"](https://github.com/PrimeIntellect-ai/prime-rl/blob/v0.13.0/docs/overview.md); the end-to-end RL check needs 2 GPUs | yes, `verifiers` environments | not stated | installed from source; not on PyPI |
| [ART](https://github.com/OpenPipe/ART) | 0.5.24 (2026-11-04) | yes; inference is blocked while training | yes, its purpose | not stated | backend pins [unsloth 2026.3.3, trl 0.20.0, torch 2.11](https://pypi.org/project/openpipe-art/), so the stack is about 9 months old; README leads with the W&B paid service |
| [SkyRL](https://github.com/NovaSky-AI/SkyRL) | 0.5.0 (2026-11-17) | not verified (docs site was down) | yes, `skyrl-gym` | [Linux-only extras](https://pypi.org/project/skyrl/) | implements the Tinker API on local GPUs |
| [Axolotl](https://github.com/axolotl-ai-cloud/axolotl) | 0.22.0 (2026-12-14) | SFT yes; the [GRPO doc example](https://github.com/axolotl-ai-cloud/axolotl/blob/main/docs/rlhf.qmd) uses 4 GPUs | through NeMo Gym integration | not stated | YAML driven; pins `trl==1.19.0` |
| [LLaMA-Factory](https://github.com/hiyouga/LlamaFactory) | 0.9.5 (2026-05-30) | SFT yes | no: README lists PPO, DPO, KTO, ORPO and points to EasyR1 for GRPO | not verified | slowest release pace of the group |

Versions are from the GitHub releases and PyPI pages of each project.

- TRL 1.20.0 relevant changes: vLLM range `>=0.23.0,<0.36.0`; -56% training time per optimizer step on Qwen3-0.6B/H100 from sorting and trimming padding [measured by vendor]; async tool calls of all completions run together (9.7 s to 2.7 s per step with a 1 s tool); logged completions have secrets redacted — [release notes](https://github.com/huggingface/trl/releases/tag/v1.20.0)
- TRL tool loop needs a prefix-preserving chat template. Qwen2.5 is a recognised family, and the docs name `Qwen2.5-Coder-7B-Instruct` explicitly — [TRL chat templates](https://github.com/huggingface/trl/blob/v1.20.0/docs/source/chat_templates.md)
- TRL warns to run model-written code "in a sandbox that doesn't hold your tokens" — [TRL GRPO docs](https://github.com/huggingface/trl/blob/v1.20.0/docs/source/grpo_trainer.md)
- `AsyncGRPOTrainer` always needs a separate vLLM server **on different GPUs**; it has no colocate mode, so it is a Runpod-only option — [TRL async GRPO](https://github.com/huggingface/trl/blob/v1.20.0/docs/source/async_grpo_trainer.md)
- Unsloth multi-GPU GRPO: before the October 2026 fix "each rank silently trained its own copy". The maintainer says DDP now works and was checked with Qwen2.5-0.5B on 2 ranks; launch with `torchrun` and set `ddp_find_unused_parameters=False` — [unsloth #3901, 2026-10-09](https://github.com/unslothai/unsloth/issues/3901)

**Version pinning**
- Unsloth 2026.12.14 on PyPI requires `torch<2.15`, `transformers<=5.18.0`, `trl<=1.20.0` — [PyPI](https://pypi.org/project/unsloth/)
- vLLM 0.34.0 and 0.35.0 both require `torch==2.14.0`; 0.35.0 requires `transformers>=5.16.1,<5.26` — [PyPI](https://pypi.org/project/vllm/0.35.0/)
- vLLM 0.28 and later serve bitsandbytes checkpoints only through the separate `vllm-bnb-plugin` package (0.0.3, 2026-08-24) — [vLLM bnb docs](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/quantization/bnb.md), [Unsloth's own engine pins](https://github.com/unslothai/unsloth/blob/main/studio/backend/requirements/engines/vllm-linux-cu130-torch214.in)

### Inferences
- The declared ranges intersect at **Python 3.12, torch 2.14.0, transformers 5.16.1 to 5.18.0, TRL 1.20.0, vLLM 0.35.0, vllm-bnb-plugin 0.0.3, Unsloth 2026.12.14**. This comes from reading metadata; no resolver was run. PyTorch 2.16.0 (2026-12-17) is too new for this set.
- Axolotl 0.22.0 pins `transformers==5.27.0` while vLLM 0.35.0 needs `<5.26`, so its `[vllm]` extra looks unresolvable with that vLLM (metadata reading only).
- Keep the trainer behind a small interface (`load_model`, `train_sft`, `train_grpo`). Then swapping Unsloth for plain TRL on a 24GB+ GPU is a config flag, not a rewrite.

### Gaps
- Unsloth `fast_inference` combined with TRL's `environment_factory` was not verified end to end. Unsloth has a test file for TRL tool chat templates, but no published multi-turn example on 12GB was found.
- verl, SkyRL and OpenRLHF were not found tested on a 12GB card by anyone.

## 4. Inference engines on a 3060

### Takeaway
vLLM is the right engine for the loop because batch throughput, LoRA hot-swap and sleep mode all matter. **No reproducible vLLM batch benchmark of Qwen2.5 on a 3060 exists in public**, so the planning numbers below are scaled from other cards: roughly 1,400 to 1,900 tok/s for 1.5B, 1,000 to 1,700 for 3B, and 300 to 550 for 7B AWQ.

### Cited Findings

**On an RTX 3060 12GB**
- vLLM, Qwen3-VL-4B AWQ, 16 requests in flight, temperature 0, stock card: 1,208 to 1,211 pages per hour, with roughly 1,900 prompt and 800 generated tokens per page [measured; the token averages are the author's approximation] — [GitHub report](https://github.com/Zagitta/gpu-unlock/issues/211). That works out to about 270 generated tok/s plus about 640 prompt tok/s, including image encoding [derived here]. The report concerns an out-of-tree kernel module that alters the GPU's firmware state; it is cited only for its **stock** baseline and is not a recommendation.
- llama.cpp, single stream: Qwen3-8B Q4 at 42.0 tok/s with 16K context — [singhajit.com, citing Hardware Corner](https://singhajit.com/llm-inference-speed-comparison/)
- Aggregated figures of about 62 / 260 / 340 tok/s at batch 1 / 8 / 16 for Llama 3 8B Q4 on vLLM exist, but the page says it did no benchmarking of its own and its sources cannot be traced — [SpecPicks](https://specpicks.com/reviews/vllm-0-21-intel-gpu-support-budget-ai-rig-2026). **Treat as unverified.**

**On other cards, used for scaling**
- RTX A5000 24GB (Ampere, 8,192 CUDA cores), vLLM, 16-bit, 100-token prompts, 50 / 300 concurrent requests, output tok/s: DeepSeek-R1-Distill-Qwen-1.5B 3,274 / 4,080; Qwen2.5-3B-Instruct 2,304 / 3,911; DeepSeek-R1-Distill-Qwen-7B 1,349 / 2,019 [measured; vLLM version not stated] — [DatabaseMart, updated 2026-10-29](https://www.databasemart.com/blog/vllm-gpu-benchmark-a5000)
- RTX 4090 **under WSL2**, vLLM 0.26.0, Qwen2.5-7B, 512 in / 128 out: AWQ int4 at 32 concurrent gives 1,542 tok/s; llama.cpp Q4_K_M in the same test gives 756 tok/s; BF16 saturates at 1,591 to 1,619 tok/s [measured] — [arXiv 2612.28002](https://arxiv.org/html/2612.28002)
- In that study AWQ did not raise saturated throughput over BF16 (1,607 against 1,606 tok/s). Its benefit was memory: the KV cache was 47% full instead of 87%, with no preemptions. The authors warn that an earlier pair of runs showed a much larger AWQ advantage, so the near-parity "is sensitive to run selection" — [same paper](https://arxiv.org/html/2612.28002)
- In one session of that study vLLM lost 59%, 37% and 44% of its throughput at 1, 8 and 32 concurrent requests when the HTTP client reused connections; the cause is unknown — [same paper](https://arxiv.org/html/2612.28002). Offline batch generation inside one Python process avoids HTTP altogether
- Card specs: RTX 3060 has 3,584 cores and a 192-bit bus ([NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/30-series/rtx-3060-3060ti/)) and about 360 GB/s, against about 1,010 GB/s for the 4090 ([getdeploying, third party](https://getdeploying.com/gpus/nvidia-rtx-3060-vs-nvidia-rtx-4090)); the A5000 has 768 GB/s ([NVIDIA datasheet](https://www.nvidia.com/content/dam/en-zz/Solutions/products/workstations/nvidia-rtx-a5000-datasheet.pdf))

**Features**

| Engine | Version | Batch serving | LoRA | Sleep / memory release | Native Windows |
|---|---|---|---|---|---|
| vLLM | 0.35.0 (2026-12-08) | continuous batching, [prefix caching](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/automatic_prefix_caching.md) | [several adapters per server, runtime loading, in-place reload](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/lora.md) | [level 1 and level 2 sleep](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/sleep_mode.md) | [no; WSL2](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/getting_started/installation/gpu.md) |
| SGLang | 1.0.1 (2026-12-19) | yes | not checked | not checked | not checked |
| llama.cpp | b13595 (2026-12-22) | [parallel slots, continuous batching, prompt cache](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | adapters loaded at start, scale changed at runtime | stop the process | yes |
| ExLlamaV3 | 1.7.5 (2026-12-19) | [dynamic batching](https://github.com/turboderp-org/exllamav3) | not checked | not checked | yes (CUDA wheels) |

- Sleep level 1 copies weights to CPU RAM; level 2 discards them, which suits RL because new weights are pushed anyway — [vLLM sleep mode](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/sleep_mode.md). TRL uses level 2 — [TRL source](https://github.com/huggingface/trl/blob/v1.20.0/trl/generation/vllm_generation.py)

### Inferences
Scaling to the 3060 [estimate]: A5000 figures x 0.44 to 0.47 (core and bandwidth ratios); 4090 AWQ figure x 0.22 to 0.36.

| Model on the 3060 | Planning range, output tok/s | Basis |
|---|---:|---|
| 1.5B BF16 | 1,400 to 1,900 | A5000, 50 to 300 concurrent |
| 3B BF16 | 1,000 to 1,700 | A5000; the upper end needs more KV cache than 12GB comfortably allows |
| 7B AWQ | 300 to 550 | 4090 AWQ, cross-checked by the 3060 4B AWQ baseline above |
| 0.5B BF16 | no basis found | measure it |

- Best-of-N sampling suits prefix caching: the 8 samples of one prompt share the whole prompt, so prefill is paid once.
- 4-bit is needed on the 3060 to make the 7B fit. Do not count on it for extra speed at saturation, since the only evidence found is mixed.

### Gaps
- No measured 0.5B, 1.5B, 3B or 7B vLLM throughput on a 3060. A 10-minute `vllm bench throughput` per size closes this and should gate all wall-clock planning.
- SGLang's WSL2 support and LoRA/sleep features were not checked.

## 5. Wall-clock for one iteration

### Takeaway
For 2,000 prompts x 8 samples x 512 tokens plus a LoRA epoch, plan on roughly **2 to 3 hours with 1.5B, 3 to 4 hours with 3B, and 7 to 11 hours with 7B** on the 3060. Generation dominates, so pilots should start at 1.5B with fewer prompts.

### Cited Findings
- Training throughput anchor: 739 to 743 tok/s for a 4.02B model in QLoRA on the 3060 [measured] — [halo #255](https://github.com/whitecircle/halo/issues/255)
- A consumer guide lists 500 to 600 tok/s and 2 to 4 hours for 5,000 examples with a 7B QLoRA on the 3060, without publishing logs — [InsiderLLM guide](https://insiderllm.com/guides/lora-training-consumer-hardware/)
- Published RL papers put rollout at up to 70% of total RL training time — [QuRL](https://arxiv.org/abs/2602.13953), [Jet-RL](https://arxiv.org/abs/2601.14243)

### Inferences
**All of the following is an estimate.** Upper bound: every sample uses all 512 tokens.

- Generation: 2,000 x 8 x 512 = **8,192,000 output tokens**; time = tokens / throughput.
- Verification: 16,000 executions. At 2 s each on 12 workers: 16,000 x 2 / 12 = 2,667 s = 0.74 h. It uses the CPU and can overlap generation. The 2 s is an assumption; the real figure depends on the test suites.
- Training: assume 4,000 accepted samples x 900 tokens = 3.6M tokens, one epoch. Speed is scaled from the 4B measurement by parameter count: 740 x 4.02 / params.
- Evaluation: 1,000 problems x 512 tokens = 512,000 tokens, one sample each.

| Model | Generation | Train speed (scaled) | Training | Evaluation | GPU total | If verification does not overlap |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B | 1.2 to 1.6 h | ~1,930 tok/s | 0.5 h | 0.1 h | **1.8 to 2.2 h** | 2.6 to 3.0 h |
| 3B | 1.3 to 2.3 h | ~960 tok/s | 1.0 h | 0.1 h | **2.5 to 3.4 h** | 3.2 to 4.2 h |
| 7B (AWQ generation, QLoRA training) | 4.1 to 7.6 h | ~390 tok/s | 2.6 h | 0.3 to 0.5 h | **7.0 to 10.6 h** | 7.7 to 11.3 h |

- Model load, compile and checkpoint overhead is excluded. Add 5 to 15 minutes per phase until measured.
- The 1.5B training speed is the weakest number: linear scaling is optimistic for small models. The measured RTX 4060 figures (360 to 628 tok/s, older stack, no Flash Attention) suggest it could take up to 2 to 3 times longer.
- A sensible pilot is 200 prompts x 8 samples x 512 tokens on the 1.5B: about 819,000 tokens, or 7 to 10 minutes of generation.

### Gaps
- None of these times has been measured on the target machine.

## 6. Determinism, reproducibility and train/inference mismatch

### Takeaway
Seeds alone do not make vLLM reproducible. The mismatch between the sampling engine and the trainer can by itself collapse RL, and quantized rollouts make it worse. Keep precision identical on both sides where memory allows, keep importance-sampling correction on, and decide promotions on repeated evaluation rather than on one run.

### Cited Findings
- vLLM "does not guarantee the reproducibility of the results by default". Offline it needs `VLLM_ENABLE_V1_MULTIPROCESSING=0` or batch invariance; online only batch invariance works. Even then results repeat only on the same hardware and vLLM version — [vLLM reproducibility](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/usage/reproducibility.md)
- Batch invariance (`VLLM_BATCH_INVARIANT=1`) is in beta and needs NVIDIA compute capability 8.0 or higher — [vLLM batch invariance](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/batch_invariance.md). The RTX 3060 is `sm_86`, so it qualifies — [halo #255](https://github.com/whitecircle/halo/issues/255)
- Size of the effect on a 3060: at temperature 0 with 16 concurrent requests, two identical runs agreed on 111 of 120 outputs [measured] — [GitHub report](https://github.com/Zagitta/gpu-unlock/issues/211)
- Small token-level numerical disagreements between engines "can independently cause training collapse" — [Zhong et al., 2026](https://arxiv.org/abs/2605.14220)
- BF16 training with FP8 rollouts "suffers from severe training instability and catastrophic accuracy collapse" on long rollouts — [Jet-RL](https://arxiv.org/abs/2601.14243). QaRL reports a 5.5-point advantage over plain quantized rollouts by aligning the trainer's forward pass with the quantized rollout (Qwen3-30B-A3B, math) — [QaRL](https://arxiv.org/abs/2604.07853)
- TRL enables sequence-level masked importance sampling by default for vLLM generation to address this — [TRL GRPO docs](https://github.com/huggingface/trl/blob/v1.20.0/docs/source/grpo_trainer.md). Unsloth also turns the correction on with vLLM — [Unsloth advanced RL](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/advanced-rl-documentation.md)
- Unsloth reports float16 being more stable than bfloat16 for RL in its own tests, following [arXiv 2510.26788](https://arxiv.org/abs/2510.26788) — [Unsloth FP16 vs BF16](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/advanced-rl-documentation/fp16-vs-bf16-for-rl.md)

### Inferences
- On 12GB the cleanest RL setting is **1.5B with bf16 or fp16 on both sides**. The 7B forces 4-bit weights, and an AWQ generator paired with an NF4 trainer is two different policies. If 7B GRPO is attempted, use the same bnb-4bit weights on both sides (Unsloth's shared weights do this).
- Short completions (512 to 1,024 tokens) reduce exposure, since the reported collapses are on long rollouts.
- For an evaluation gate, run batch-invariant mode with a fixed seed and vLLM version, or evaluate several seeds and use a paired test. Nine changed outputs in 120 is larger than many per-iteration gains.
- Log per iteration: git commit, `uv.lock` hash, model and adapter hashes, vLLM/torch/driver versions, seeds, sampling parameters, dataset hash.

### Gaps
- No study of **4-bit NF4** rollouts with QLoRA GRPO on small models was found; the evidence is for FP8, INT8 and similar.
- The throughput cost of batch invariance on a 3060 is unknown.

## 7. WSL2 details that bite

### Takeaway
Keep the distribution's virtual disk on a drive with room to spare. Docker Desktop's data disk defaults to C: and can grow past 100 GB. Raise WSL memory above the 16 GB default on a 32 GB host, and keep repositories, models and datasets inside the Linux file system rather than on `/mnt/<drive>`.

### Cited Findings

**Test machine (read-only lookups, 2026-12-22)**
- WSL 2.7.8.0, kernel 6.18.33.1.
- `nvidia-smi`: driver 610.88, CUDA 13.3, 859 MiB of 12,288 MiB in use by the desktop, 170 W cap.

**Documentation**
- WSL memory defaults to 50% of Windows RAM; swap defaults to 25% of RAM and lives at `%Temp%\swap.vhdx` — [Microsoft wsl-config](https://learn.microsoft.com/windows/wsl/wsl-config)
- `wsl --manage <distro> --move <location>` moves a distribution — [WSL source strings](https://github.com/microsoft/WSL/blob/master/localization/strings/en-US/Resources.resw)
- Docker Desktop stores WSL data at `C:\Users\[USERNAME]\AppData\Local\Docker\wsl` by default; change it in Settings, Resources, Advanced — [Docker WSL docs](https://docs.docker.com/desktop/features/wsl/)
- Microsoft: "For the fastest performance speed, store your files in the WSL file system" when working from Linux — [WSL file systems](https://learn.microsoft.com/windows/wsl/filesystems)
- NVIDIA: do not install a Linux display driver inside WSL; pinned system memory "is limited"; full unified memory is unsupported; `nvidia-smi` has a reduced feature set — [CUDA on WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)
- vLLM turns pinned memory **off by default on WSL2**; `VLLM_WSL2_ENABLE_PIN_MEMORY=1` turns it on. It warns that Windows caps pinned memory at roughly 50% of physical RAM and that overuse can hang the host (this warning is raised for CPU offload combined with CUDA graphs) — [vLLM v0.35.0 cuda.py](https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/platforms/cuda.py)
- Startup failure "UVA is not available" on WSL2 affected versions around 0.26 to 0.28; the workaround was `VLLM_USE_V2_MODEL_RUNNER=0`. The fix merged on 2026-09-15 and is an ancestor of v0.30.0 — [vllm #54652](https://github.com/vllm-project/vllm/issues/54652), [PR #56908](https://github.com/vllm-project/vllm/pull/56908)
- Sleep level 1 on WSL2 silently stopped applying a LoRA adapter after wake in vLLM 0.27.1 (seen with a NemotronH model on 2 GPUs). Fixed by #53508 and confirmed on the reporter's rig — [vllm #53888](https://github.com/vllm-project/vllm/issues/53888)
- vLLM 0.33 and later wheels are built for CUDA 13 and need a driver that supports it; 0.32.0 is the last with CUDA 12.9 binaries — [vLLM CUDA install](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/getting_started/installation/gpu.cuda.inc.md)

### Inferences
- Suggested `.wslconfig` additions: `memory=24GB`, `swap=16GB`, and `swapFile=` on the drive with free space. By default the swap file goes to C:.
- Driver 610.88 reports CUDA 13.3, so current vLLM wheels are supported.
- The custom WSL kernel is a variable to rule out first if CUDA misbehaves: comment the line out and retest with the stock kernel.
- Use vLLM 0.30 or newer; older pins hit the UVA failure.
- After any sleep/wake cycle, assert that the adapter is live (a fixed prompt must differ between base and adapter). The LoRA bug above failed silently.
- Set `gpu_memory_utilization` to about 0.85: the desktop already holds 0.86 GB, and the fraction is of the total 12 GB.

### Gaps
- No measured `/mnt/d` versus ext4 numbers were collected; the advice rests on Microsoft's guidance.

## 8. Runpod: prices, features and migration

### Takeaway
An RTX 4090 costs $0.89/h Secure or $0.34/h Community and is the natural next step: 24 GB holds the 7B unquantized for generation. **Runpod no longer sells spot instances or savings plans.** Network volumes work only in Secure Cloud. Ship one Docker image and one lockfile to both places.

### Cited Findings

Pod prices per GPU-hour. Secure is from the [pricing page](https://www.runpod.io/pricing); Community is the `communityPrice` field of Runpod's public GraphQL endpoint (`api.runpod.io/graphql`, `gpuTypes`), read 2026-12-22. The pricing page itself does not list Community prices, and availability was not checked.

| GPU | VRAM | Secure | Community |
|---|---:|---:|---:|
| RTX 3090 | 24 GB | $0.50 | $0.22 |
| RTX 4090 | 24 GB | $0.89 | $0.34 |
| RTX 5090 | 32 GB | $1.39 | $0.69 |
| A40 | 48 GB | $0.59 | not offered (flag is false) |
| L40S | 48 GB | $1.09 | $0.79 |
| A100 PCIe / SXM | 80 GB | $2.09 / $2.19 | $1.19 / $1.39 |
| H100 PCIe / SXM | 80 GB | $2.89 / $4.39 | $1.99 / $2.69 |

- Spot: the pricing page answers "No. Runpod sells on-demand pods, billed per second" — [pricing](https://www.runpod.io/pricing). The API's spot fields are null for every GPU. Savings plans "can no longer be purchased" — [Pod pricing docs](https://docs.runpod.io/pods/pricing.md)
- Community Cloud is peer-to-peer with variable reliability, and Runpod "is no longer accepting new hosts" for it — [choose a Pod](https://docs.runpod.io/pods/choose-a-pod.md). Community Pods have no guaranteed public IP, so SSH may not be reachable — [runpodctl pod](https://docs.runpod.io/runpodctl/reference/runpodctl-pod.md)
- Storage: container disk $0.10/GB/month; volume disk $0.10 running and $0.20 stopped; network volume $0.09; no ingress or egress fees — [Pod pricing docs](https://docs.runpod.io/pods/pricing.md). The Serverless page still says $0.07 for network volumes, so Runpod's own pages disagree — [Serverless pricing docs](https://docs.runpod.io/serverless/pricing.md)
- Network volumes: Secure Cloud only, mounted at `/workspace`, 200 to 400 MB/s typical, can grow but not shrink, S3-compatible access — [network volumes](https://docs.runpod.io/storage/network-volumes.md)
- At a $0 balance, Pods without a network volume are **terminated and their data is lost** — [Pod pricing docs](https://docs.runpod.io/pods/pricing.md)
- Serverless, per hour: 4090 $1.34, 5090 $1.89, A40/A6000 $1.22, L40S $1.89, A100 $2.99, H100 $5.89 — [pricing](https://www.runpod.io/pricing). Flex workers scale to zero and are billed per second including model load — [Serverless pricing docs](https://docs.runpod.io/serverless/pricing.md)
- Tooling: `runpodctl` 3.2.0 (2026-12-09) and the `runpod` Python SDK 2.5.0 (2026-12-11) — [runpodctl](https://github.com/runpod/runpodctl/releases), [runpod-python](https://github.com/runpod/runpod-python/releases). `runpodctl pod create` accepts `--image`, `--gpu-id`, `--gpu-count`, `--cloud-type`, `--network-volume-id`, `--env` and `--min-cuda-version` — [reference](https://docs.runpod.io/runpodctl/reference/runpodctl-pod.md)
- Templates bundle image, disk sizes, ports and environment variables; custom ones can be private — [templates](https://docs.runpod.io/pods/templates/overview.md)

### Inferences

**Cost of the section 5 iteration with the 7B on one RTX 4090 [estimate]**
- Generation: 8,192,000 / 1,542 to 1,619 tok/s (measured, section 4) = 1.4 to 1.5 h.
- Training: about 1 h, using InsiderLLM's roughly 2.6x ratio between 4090 and 3060 times (weak source).
- About 2.6 h with evaluation, so **$2.30 Secure or $0.90 Community per iteration**, against 7 to 11 h on the 3060.
- Ten iterations take about 26 h: $23 Secure or $9 Community. A 100 GB network volume adds $9 per month.

**Migration recipe**
1. One repository, one `uv.lock`, one Dockerfile on a CUDA 13 base. Code reads every path and size from a config file (`profile: local-3060` or `profile: runpod-4090`).
2. Build and test the image locally under WSL2, push it to a registry, and create the Pod with `--image` and `--min-cuda-version 13.0`. Without that flag a Pod can land on a host whose driver cannot run current vLLM wheels.
3. Mount a network volume at `/workspace` for models, datasets, adapters and run logs (Secure Cloud). On Community, sync checkpoints out continuously instead.
4. Only the profile changes: 4-bit off on 24GB+ for generation, larger batches, `torchrun` for DDP, `AsyncGRPOTrainer` with a separate vLLM GPU from two GPUs up.
5. Use Pods for training. Serverless costs about 1.5 times the Pod price per hour (4090: $1.34 against $0.89), so it suits bursty evaluation only.
6. Put a hard stop in the job (stop the Pod on completion or after N hours), and give the Pod a scoped API key, never the main account key.

- A40 at $0.59 with 48 GB is the cheapest Secure option for 7B GRPO in 16-bit LoRA, though it is an older and slower chip than the 4090.

### Gaps
- Live availability per GPU type and region was not checked.
- No measured training throughput for Qwen2.5-Coder on a Runpod GPU was found.

## 9. Recommended stack

### Takeaway
Start with **Qwen2.5-Coder-1.5B-Instruct** for the full loop and RL, and use **Qwen2.5-Coder-7B-Instruct** (QLoRA, separate generate and train processes) once the harness works. Move the 7B to a Runpod 4090 when iteration time becomes the bottleneck.

### Cited Findings
- The components and their evidence are in sections 2 to 8. Decisive items: measured 3060 training numbers ([halo #255](https://github.com/whitecircle/halo/issues/255)); TRL's unquantized vLLM copy ([source](https://github.com/huggingface/trl/blob/v1.20.0/trl/generation/vllm_generation.py)); Unsloth's shared weights ([docs](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/memory-efficient-rl.md)); the 3B's non-commercial licence ([LICENSE](https://huggingface.co/Qwen/Qwen2.5-Coder-3B/blob/main/LICENSE)).

### Inferences

| Layer | Choice |
|---|---|
| OS | WSL2 Ubuntu on D: (already there), same container image as Runpod |
| Environment | uv, Python 3.12, torch 2.14.0, transformers 5.18.0, TRL 1.20.0, vLLM 0.35.0, vllm-bnb-plugin 0.0.3, Unsloth 2026.12.14 |
| Phase A: generate, verify, select, SFT | vLLM offline batch, sandboxed execution, TRL `SFTTrainer` with fused loss. Separate processes, any size up to 7B |
| Phase B: GRPO | 1.5B: plain TRL colocate with `vllm_enable_sleep_mode=True`, 16-bit on both sides. 3B/7B: the same script loading through Unsloth with Standby |
| Multi-turn | TRL `tools=` / `environment_factory=` with a tolerant tool-call parser |
| Cloud | Runpod 4090 (Secure for persistent work), then multi-GPU DDP or verl/SkyRL if agentic RL outgrows TRL |

Order of first local measurements: (1) resolver check of the pinned set; (2) `vllm bench throughput` for 0.5B, 1.5B, 3B and 7B-AWQ; (3) 20 QLoRA steps of the 7B at 2,048 and 4,096 tokens with peak memory; (4) 10 GRPO steps of the 1.5B, then the 7B with Unsloth; (5) the same evaluation twice, to size the noise floor.

### Gaps
- The pinned set has not been installed together.
- GRPO on 12GB is unproven for every size in this family.
- 7B GRPO on 12GB is the single riskiest assumption; do not plan milestones on it before step 4.
