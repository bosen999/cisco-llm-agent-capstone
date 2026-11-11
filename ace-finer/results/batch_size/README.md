# Batch size sweep (FiNER, GPT-5 mini)

Run by Yuwei, Nov 8–9, 2026. One run per setting so far.

## Setup

Same shared settings as every FiNER run (`scripts/run_finer.sh`), only the batch size changes.

- ACE `82709de` + patch 01 only (`be9674a` in the run checkout)
- gpt-5-mini for Generator, Reflector and Curator, OpenAI direct
- offline, 1 epoch, `max_num_rounds=3`, `eval_steps=100`, `save_steps=50`, `test_workers=20`
- `--json_mode`, `--max_tokens 16384`, `--no-augmented_shuffling`
- Data: train 500 / val 250 (seed 42, `SPLIT=sub500`) / test 441 (full official set)
- Started with `scripts/run_queue.sh` (bs=4, then bs=10)

## Results

| Batch size | Test before training | Test after training | Gain | Fully correct samples | Best val (step) | Runtime | Est. cost* |
|---|---|---|---|---|---|---|---|
| 4 | 0.749 | 0.777 | +2.7 pp | 183 → 210 | 0.798 (300) | 9.5 h | $85 |
| 10 | 0.738 | 0.765 | +2.7 pp | 175 → 197 | 0.803 (500) | 3.7 h | $49 |

\* Estimated from logged tokens at GPT-5 mini list price. ACE does not log prompt-caching discounts, so the real charge is lower.

"Test after training" uses the playbook with the best validation accuracy. Accuracy is ACE's default per-label accuracy over 441 samples × 4 labels.

## Validation accuracy and playbook size during training

| Step | bs=4 val | bs=4 playbook (tokens / bullets) | bs=10 val | bs=10 playbook (tokens / bullets) |
|---|---|---|---|---|
| 100 | 0.786 | 22k / 125 | 0.800 | 12k / 83 |
| 200 | 0.795 | 48k / 223 | 0.778 | 24k / 155 |
| 300 | **0.798** | 76k / 319 | 0.789 | 38k / 222 |
| 400 | 0.785 | 102k / 396 | 0.797 | 50k / 272 |
| 500 | 0.779 | 125k / 462 | **0.803** | 61k / 324 |

## What we see

- Both batch sizes gain the same 2.7 pp on test. The final scores differ by 1.2 pp, but the pre-training scores already differ by 1.1 pp (evaluation noise), so compare the gains, not the final scores.
- bs=10 reaches the same gain about 2.6× faster and at about 40% lower estimated cost.
- The playbook grows about twice as fast with bs=4 (125k vs 61k tokens at step 500). `playbook_token_budget=80000` is only a hint in the Curator prompt, not a hard limit, so bs=4 went past it.
- With bs=4, validation accuracy peaks at step 300 and then drops as the playbook keeps growing. bs=10 is still rising at step 500.
- Rule-usage tracking works at full scale with `json_mode`: the Generator's cited bullet IDs were captured for 738 / 743 (bs=4) and 719 / 733 (bs=10) training samples, versus 0 in our earlier json_mode-off runs.
- One run per setting: small differences should not be read as real. The zero-shot accuracy already differs by ~1 pp between the two runs under identical settings, and we have not yet measured variation across training runs.

## Files (per run folder)

- `summary.json`: settings, test and val metrics, playbook growth, tokens, estimated cost, runtime
- `final_results.json`, `train_results.json`, `val_results.json`, `initial_test_results.json`, `final_test_results.json`, `pre_train_post_train_results.json`, `run_config.json`: ACE's own outputs
- `best_playbook.txt` (used for the final test), `final_playbook.txt`, `intermediate_playbooks/` (every 50 steps)
- `curator_operations_diff.jsonl`: every Curator change
- `bullet_usage_log.jsonl.gz`: which playbook bullets the Generator cited for each training sample, and whether the answer was correct (gzipped)
- `llm_usage.sanitized.json`: per call role, model, tokens and seconds (no prompts or responses)
- `run_info.txt`: start time, ACE commit, split, cost limit, extra args

Not committed: `detailed_llm_logs/` (full prompts and responses, about 1 GB per run). It stays in the local ACE checkout.

Notes:
- bs=4's `run_info.txt` shows the starting cost limit of $120. It was raised to $200 during the run (the cost watch was swapped; the run itself was not restarted). bs=10 ran with $200.
- An earlier bs=4 attempt was stopped after the initial test (~$1.8) to raise the cost limit. Its outputs are not used.
- 5 of ~8,650 LLM calls hit the 16,384-token output limit and returned empty responses (bs=4: 2 Generator, 2 Reflector; bs=10: 1 Reflector). At most 1 falls in a final test, so the effect on reported accuracy is at most ~0.2 pp.
- "Test before training" is each run's own zero-shot evaluation (ACE prompt template, empty playbook). It differs by ~1 pp between the two runs, so compare gains within each run.

## For later ablations

Everything needed to run playbook ablations without retraining is here:

- **Random / section drop, dedup:** start from `best_playbook.txt` (or any file in `intermediate_playbooks/`), edit it, and evaluate with `--mode eval_only --initial_playbook_path <file>` on the same 441 test set.
- **Counter-based drop (e.g. remove harmful or never-used bullets):** helpful/harmful counts are in the playbook lines; `bullet_usage_log.jsonl.gz` shows which bullets were cited on which samples and whether the answer was right.
- **Playbook growth / bloat analysis:** `intermediate_playbooks/` (every 50 steps) and `curator_operations_diff.jsonl`.
- **Transfer to a smaller model:** evaluate `best_playbook.txt` with the smaller model in `eval_only` mode.

The full LLM logs stay local in `ace-finer-work/results/finer/` if we need exact prompts or responses later.

## Reproduce

```bash
ACE_DIR=/path/to/ace-finer-work bash scripts/use_split.sh
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=200 \
  bash scripts/run_train.sh bs4_sub500_noshuf --batch_size 4 --no-augmented_shuffling
python3 scripts/collect_run.py /path/to/ace-finer-work/results/finer/bs4_sub500_noshuf results/batch_size/bs4_sub500_noshuf
```
