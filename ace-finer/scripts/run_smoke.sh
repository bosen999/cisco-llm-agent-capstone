#!/bin/bash
# FiNER smoke test: GPT-5 mini, offline, bs=1, 20/10/10 samples.
# Usage (ACE_DIR = your local clone of ace-agent/ace with the patches applied):
#   ACE_DIR=/path/to/ace bash run_smoke.sh json     # json_mode on (our default)
#   ACE_DIR=/path/to/ace bash run_smoke.sh regex    # json_mode off, relies on patch 02
# The script temporarily points sample_config.json at the smoke files and restores it on exit.
# Do not run two copies at the same time: the second one would back up the already-modified config.
set -e
MODE=${1:-json}
EXTRA=""; [ "$MODE" = "json" ] && EXTRA="--json_mode"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${ACE_DIR:?set ACE_DIR to your ace repo}"
DATA=eval/finance/data
CFG=$DATA/sample_config.json
OUT=results/smoke_gpt5mini_$MODE

head -20 $DATA/finer_train_batched_1000_samples.jsonl > $DATA/smoke_train_20.jsonl
head -10 $DATA/finer_val_batched_500_samples.jsonl   > $DATA/smoke_val_10.jsonl
head -10 $DATA/finer_test_subset_006_seed42.jsonl    > $DATA/smoke_test_10.jsonl

cp $CFG $CFG.before_smoke
trap 'cp $CFG.before_smoke $CFG; echo "sample_config.json restored"' EXIT
python3 - <<'PY'
import json
p = "eval/finance/data/sample_config.json"
c = json.load(open(p))
c["finer"] = {"train_data": "./eval/finance/data/smoke_train_20.jsonl",
              "val_data":   "./eval/finance/data/smoke_val_10.jsonl",
              "test_data":  "./eval/finance/data/smoke_test_10.jsonl"}
json.dump(c, open(p, "w"), indent=4)
PY

uv run python -m eval.finance.run \
  --task_name finer --mode offline --api_provider openai \
  --generator_model gpt-5-mini --reflector_model gpt-5-mini --curator_model gpt-5-mini \
  --max_num_rounds 3 --batch_size 1 --eval_steps 10 --save_steps 10 \
  --max_tokens 16384 --test_workers 5 $EXTRA \
  --save_path $OUT

python3 "$HERE/check_smoke.py" $OUT
