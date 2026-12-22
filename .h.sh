cd /mnt/d/rsi-lab; L="bash scripts/lab.sh"; P=~/runs/pilot; M=Qwen/Qwen2.5-Coder-1.5B-Instruct
until [ -f $P/ace.summary.json ]; do sleep 5; done
$L python -m rsilab.train_sft --data $P/sft_random.jsonl --out $P/lora_random --model $M > $P/train_random.log 2>&1
export SETS="humaneval mbpp"
bash scripts/baseline.sh pilot_random $M $P/lora_random >/dev/null
TEMP=0.5 bash scripts/baseline.sh base15_t05 $M >/dev/null
for c in base15_seed7 pilot_lora pilot_random base15_t05; do echo "== base15 vs $c"; $L python scripts/compare.py base15 $c; done
echo "== random vs tests"; $L python scripts/compare.py pilot_random pilot_lora
echo "== t0.5 vs tests"; $L python scripts/compare.py base15_t05 pilot_lora
