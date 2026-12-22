"""LoRA fine-tuning on accepted samples. Runs as its own process.

python -m rsilab.train_sft --data sft.jsonl --out adapter --model Qwen/...
Each data line is {"prompt": user text, "completion": assistant text}.
"""

import argparse
import json
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--resume-adapter", help="continue this LoRA instead of a new one")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=32)
    parser.add_argument("--max-length", type=int, default=2048)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--accumulate", type=int, default=4)
    args = parser.parse_args()

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from trl import SFTConfig, SFTTrainer

    with open(args.data, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    data = Dataset.from_list(
        [
            {
                "prompt": [{"role": "user", "content": r["prompt"]}],
                "completion": [{"role": "assistant", "content": r["completion"]}],
            }
            for r in rows
        ]
    )
    config = SFTConfig(
        output_dir=str(args.out),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.accumulate,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=5,
        include_num_input_tokens_seen="non_padding",
        max_length=args.max_length,
        bf16=True,
        gradient_checkpointing=True,
        logging_steps=5,
        save_strategy="no",
        report_to="none",
        seed=args.seed,
        data_seed=args.seed,
        model_init_kwargs={"dtype": "bfloat16"},
    )
    lora = LoraConfig(
        r=args.rank, lora_alpha=2 * args.rank, target_modules="all-linear", task_type="CAUSAL_LM"
    )
    model = args.model
    if args.resume_adapter:
        from peft import AutoPeftModelForCausalLM

        config.model_init_kwargs = None
        model = AutoPeftModelForCausalLM.from_pretrained(
            args.resume_adapter, dtype=torch.bfloat16, is_trainable=True
        )
        lora = None
    trainer = SFTTrainer(model=model, args=config, train_dataset=data, peft_config=lora)
    start = time.monotonic()
    result = trainer.train()
    seconds = time.monotonic() - start
    trainer.save_model(str(args.out))
    stats = {
        "args": {k: str(v) for k, v in vars(args).items()},
        "examples": len(rows),
        "steps": result.global_step,
        "seconds": round(seconds, 1),
        "tokens_per_second": round(trainer.state.num_input_tokens_seen / seconds, 1),
        "peak_gib": round(torch.cuda.max_memory_reserved() / 2**30, 2),
        "loss": [round(h["loss"], 4) for h in trainer.state.log_history if "loss" in h],
    }
    (args.out / "stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
