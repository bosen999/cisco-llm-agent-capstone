#!/bin/bash
# Shared run settings for all FiNER experiments. Only change the parameter being tested.
# Usage:
#   ACE_DIR=/path/to/ace bash run_finer.sh <save_name> [extra args]
# Examples:
#   ACE_DIR=... bash run_finer.sh anchor_s1
#   ACE_DIR=... bash run_finer.sh bs4_s1 --batch_size 4
#   ACE_DIR=... bash run_finer.sh rounds0_s1 --max_num_rounds 0
# Data split is whatever eval/finance/data/sample_config.json points to (see README).
set -e
NAME=${1:?give a save name}; shift
cd "${ACE_DIR:?set ACE_DIR to your ace repo}"
uv run python -m eval.finance.run \
  --task_name finer --mode offline --api_provider openai \
  --generator_model gpt-5-mini --reflector_model gpt-5-mini --curator_model gpt-5-mini \
  --json_mode --max_tokens 16384 \
  --max_num_rounds 3 --batch_size 1 --eval_steps 100 --save_steps 50 --test_workers 20 \
  --save_path results/finer/$NAME "$@"
