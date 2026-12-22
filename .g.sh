cd /mnt/d/rsi-lab; L="bash scripts/lab.sh"
$L python -m rsilab.generate --problems ~/data/acecode.jsonl --out ~/runs/pilot/ace.jsonl --model Qwen/Qwen2.5-Coder-1.5B-Instruct --n 8 --limit 600 --max-seqs 256 --seed 1 > ~/runs/pilot/ace.log 2>&1
tail -8 ~/runs/pilot/ace.stats.json
$L python -m rsilab.evaluate --problems ~/data/acecode.jsonl --samples ~/runs/pilot/ace.jsonl
python3 - <<'P'
import json,pathlib,collections
r=[json.loads(l) for l in open(pathlib.Path.home()/"runs/pilot/ace.scores.jsonl")]
print("passes per problem", sorted(collections.Counter(sum(x["passed"]) for x in r).items()))
P
