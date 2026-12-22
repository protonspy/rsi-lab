cd /mnt/d/rsi-lab; M=Qwen/Qwen2.5-Coder-1.5B-Instruct
SETS="humaneval mbpp" bash scripts/baseline.sh pilot_lora $M ~/runs/pilot/lora_tests
SETS="humaneval mbpp" SEED=7 bash scripts/baseline.sh base15_seed7 $M
echo "A/A"; bash scripts/lab.sh python scripts/compare.py base15 base15_seed7
echo "LoRA"; bash scripts/lab.sh python scripts/compare.py base15 pilot_lora
