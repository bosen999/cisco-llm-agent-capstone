# Small model transfer (FiNER, Qwen3.5-9B)

Does a playbook learned with GPT-5 mini help a small open model as in-context text, and does curation or compression make it help more? All runs are eval-only on the 441 test samples; nothing is fine-tuned.

- Nov 16, 2026 (Zimo): steps 1 and 2 with the bs4 / 3-round playbook, thinking on and off (sections below).
- Nov 25–26, 2026 (Yuwei): the full four-step ladder on the r1/bs4 playbook, with repeats (next section). This is the main RQ3 result.

## Main result: the four-step ladder on the r1/bs4 playbook

All four steps use one playbook, the r1/bs4 best playbook (`../playbook_ablation/r1_bs4/original.txt`, 443 rules, the same one Part 2 ablated), so differences between steps come only from pruning or compressing it. Same model and settings as below: Qwen3.5-9B on Together, thinking off (patch 03), `temperature=0`, `--json_mode --max_tokens 16384 --test_workers 20`, ACE `82709de` + patches 01 and 03.

| Step | Playbook | Rules | Runs | ACE accuracy | Mean | All 4 labels correct (mean of runs) | no_answer |
|---|---|---|---|---|---|---|---|
| 1 | none | 0 | 2 | 0.6015, 0.6015 | 0.6015 | 26.1% | 27, 20 |
| 2 | full r1/bs4 playbook | 443 | 2 | 0.6627, 0.6446 | **0.6536** | 32.0% | 11, 12 |
| 3 | pruned: rules cited on val250 only (`pruned_used_only.txt` from Part 2) | 131 | 2 | 0.6412, 0.6338 | 0.6375 | 28.7% | 9, 7 |
| 4 | compressed: GPT-5 mini rewrite into 20 short rules (`playbooks/r1bs4_compressed/`) | 20 | 1 | 0.6037 | 0.6037 | 26.3% | 24 |
| ref | GPT-5 mini, empty → same r1/bs4 playbook (`../reflection_rounds/r1_bs4_sub500_noshuf`) | | | 0.7313 → 0.7812 | | | 0 |

Paired comparisons on the 441 samples (repeats averaged per sample first; paired bootstrap, 10,000 resamples; exploratory, no multiplicity adjustment):

| Comparison | Per-label Δ [95% CI], p | All-4-correct Δ [95% CI], p |
|---|---|---|
| full vs empty | +3.91 pp [+0.74, +7.11], p = 0.017 | +5.90 pp [+1.47, +10.32], p = 0.010 |
| pruned vs empty | +2.89 pp [−0.11, +5.78], p = 0.058 | +2.61 pp [−1.47, +6.58], p = 0.23 |
| compressed vs empty | +0.68 pp [−2.69, +3.94], p = 0.72 | +0.23 pp [−4.08, +4.54], p = 0.94 |
| pruned vs full | −1.02 pp [−3.57, +1.45], p = 0.42 | −3.29 pp [−6.92, +0.23], p = 0.077 |
| compressed vs full | −3.23 pp [−6.41, −0.14], p = 0.041 | −5.67 pp [−9.86, −1.36], p = 0.010 |
| compressed vs pruned | −2.21 pp [−5.07, +0.71], p = 0.14 | −2.38 pp [−6.58, +1.81], p = 0.29 |

Per-label Δ uses the in-order label match of `analyze_small_model.py`, which reads 1–2 pp below ACE's number; all-4-correct counts match ACE's `correct` exactly. `scripts/small_model/analyze_ladder.py` produces both tables and `ladder_summary.json`.

### What we see

- **The full playbook transfers.** It raises Qwen3.5-9B from 0.601 to 0.654 on average (+5.2 pp official), about 30% of the gap to GPT-5 mini with the same playbook (0.781).
- **Curation does not make it transfer better.** Pruning to the 131 rules GPT-5 mini cited on val250 keeps about 70% of the gain with a third of the prompt (~33k vs ~104k tokens per call); it is slightly below the full playbook, but the difference is within noise. Compression to 20 rules removes the gain entirely: it matches no playbook and is clearly below the full playbook.
- In Nesreen's terms this is the "nothing beyond step 2" reading: neither step 3 nor step 4 closes more of the gap than the full playbook. The small model seems to need the concrete rules themselves; rewriting them into general guidance loses what helped.
- **Shorter prompts give fewer no-answers** (empty 20–27, compressed 24, full 11–12, pruned 7–9 at the output limit or without a final answer).
- **Run-to-run noise is large even at temperature 0.** The two empty-playbook runs have identical accuracy but only 254 of 441 identical predictions; the two full-playbook runs differ by 1.8 pp. A single run of the pruned step first looked clearly below the full playbook; with repeats the gap is within noise. Treat single-run differences under ~2 pp as noise.
- The r1/bs4 and bs4 / 3-round playbooks transfer about equally (single runs: 0.663 vs 0.643, paired +0.7 pp, n.s.).

### Notes on step 4

- `scripts/small_model/compress_playbook.py` asks GPT-5 mini (one call, about $0.03) for ~20 short imperative rules for a weaker executor, using only the playbook's content; the output is frozen and its hash recorded in `transformation.json`.
- The prompt was revised once, **before any evaluation**: the first draft (`playbooks/r1bs4_compressed_v1_faithful/`, kept, not evaluated) faithfully kept instructions that are common in the original playbook but conflict with the answer format, such as "emit top-2 candidates", "set human_review" and rationale/audit fields (the original mentions `human_review` 154 times and `top-2` 105 times), plus parser jargon. The revised prompt asks for one tag per entity, plain wording and no rule IDs. No test score was used.
- 28 of the 29 tag names in the compressed playbook appear verbatim in the original; the other is the full name of a tag the original abbreviates (`...NumberOfSharesAvailableForGrant`), a real FiNER tag.
- Compressed is one generation and one evaluation.

### Runs and cost

| Run folder | Step | Run by | Together cost |
|---|---|---|---|
| `qwen35_9b_nothink_empty` | 1 | Zimo | $0.33 |
| `qwen35_9b_nothink_empty_rep2` | 1 | Yuwei | $0.30 |
| `qwen35_9b_nothink_r1bs4`, `_rep2` | 2 | Yuwei | $7.97, $7.98 |
| `qwen35_9b_nothink_r1bs4_pruned`, `_rep2` | 3 | Yuwei | $2.55, $2.54 |
| `qwen35_9b_nothink_r1bs4_compressed` | 4 | Yuwei | $0.43 |

Yuwei's runs used her own Together account (same model, endpoint and settings as Zimo's); the Together invoice matched the logged tokens exactly. Collected with `scripts/small_model/collect_small_model.py`, which refuses runs whose launch arguments differ from the shared settings.

## Setup

- ACE `82709de` + patch 01, `SPLIT=sub500`, test set 441, started with `scripts/run_train.sh`
- `--mode eval_only` (Generator only, playbook frozen)
- All four runs use exactly the same arguments: `--api_provider together --generator_model Qwen/Qwen3.5-9B --json_mode --max_tokens 16384 --test_workers 20`
- Only `--initial_playbook_path` differs:
  - `*_empty`: none (empty playbook)
  - `*_pb_bs4`: `results/batch_size/bs4_sub500_noshuf/best_playbook.txt` (anchor bs4 + 3 rounds, best val at step 300, ~76k tokens). Checked that it was loaded: each prompt is ~81k tokens vs ~2.2k for the empty runs.
- ACE sends `temperature=0`.
- Thinking mode:
  - `qwen35_9b_nothink_*` (main result): **off**, with `patches/03-together-no-thinking.patch` (ACE commit `50d4455`). The patch only changes calls with `--api_provider together`; GPT-5 mini runs are unaffected.
  - `qwen35_9b_empty`, `qwen35_9b_pb_bs4`: Qwen default (thinking **on**), no patch 03 (ACE commit `b662a1c`). Kept as a finding.

## Steps 1–2 with the bs4 / 3-round playbook (Zimo, thinking off)

| Run | Test accuracy (official) | no_answer | Calls hitting the 16384 output limit | Accuracy on answered samples | Accuracy on the 393 samples answered in both | Runtime | Cost* |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B, empty playbook | 0.601 | 27 / 441 | 24 | 0.641 | 0.628 | 6 min | $0.33 |
| Qwen3.5-9B, bs4 best playbook | **0.643** | 21 / 441 | 21 | 0.675 | 0.662 | 11 min | $6.28 |
| Gain from the playbook | **+4.2 pp** | | | +3.4 pp | +3.4 pp | | |
| Reference: GPT-5 mini, empty → same playbook | 0.749 → 0.777 (+2.7 pp) | 0 | | | | | |

\* Together list price ($0.17 / $0.25 per 1M input / output tokens). The `cost_watch` line in the log uses GPT-5 mini prices and overstates it.

GPT-5 mini reference from `../batch_size/bs4_sub500_noshuf` (initial test and final test with the same best playbook).

## Thinking on (Qwen default)

| Run | Test accuracy (official) | no_answer | Calls hitting the 16384 output limit | Accuracy on answered samples | Accuracy on the 154 samples answered in both | Runtime | Cost* |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B, empty playbook | 0.441 | 176 / 441 | 185 | 0.734 | 0.745 | 30 min | $1.28 |
| Qwen3.5-9B, bs4 best playbook | 0.387 | 218 / 441 | 227 | 0.766 | 0.789 | 64 min | $7.36 |

## What we see

- **The GPT-5 mini playbook transfers to Qwen3.5-9B.** With thinking off, it raises test accuracy from 0.601 to 0.643 (+4.2 pp), and by +3.4 pp on the same 393 answered samples. This is at least as large as the gain for GPT-5 mini itself (+2.7 pp).
- Qwen3.5-9B without thinking is about 15 pp below GPT-5 mini (0.601 vs ~0.74). The playbook closes a bit over a quarter of that gap.
- **With thinking on, the official score is mostly a truncation measure.** With `temperature=0`, Qwen often loops in its reasoning ("Let's check if there is a tag X. Yes. ...") until it hits the 16384-token limit, so 40–49% of samples get no answer. The reasoning also appears in the response text, so `--json_mode` does not keep the output in JSON. Adding the playbook makes prompts ~81k tokens and truncation worse (176 → 218 no-answers), so official accuracy drops (0.441 → 0.387) even though answered samples get better (0.745 → 0.789 on the paired set). Turning thinking off fixes most of this (21–27 no-answers).
- When thinking does finish, it is more accurate than non-thinking (0.73–0.77 vs 0.64–0.68 on answered samples). It needs a non-zero temperature or a larger budget, which ACE's settings do not give.
- One run per setting. The GPT-5 mini baseline repeats vary by about 0.5 pp, so +4.2 pp is clearly above that noise, but it has not been repeated for Qwen yet.
- "Accuracy on answered samples" and the paired column are computed by `analyze_small_model.py` from `test_test_results.json`. They use a simple per-label match and can differ from ACE's own number by a few tenths of a point; all runs use the same method.

## Files

- `qwen35_9b_nothink_empty/`, `qwen35_9b_nothink_pb_bs4/`, `qwen35_9b_empty/`, `qwen35_9b_pb_bs4/`: `summary.json`, ACE's `final_results.json`, `test_test_results.json` (per-sample errors), `run_config.json`, `run_info.txt`
- `analyze_small_model.py`: computes the tables (`python3 analyze_small_model.py ACE_DIR/results/finer RUN_A RUN_B`; the output-limit count needs the local `detailed_llm_logs`)
- `qwen35_9b_nothink_empty_rep2/`, `qwen35_9b_nothink_r1bs4{,_rep2}/`, `qwen35_9b_nothink_r1bs4_pruned{,_rep2}/`, `qwen35_9b_nothink_r1bs4_compressed/`: the r1/bs4 ladder, same files
- `playbooks/r1bs4_compressed/`: the step-4 playbook (`playbook.txt`), the prompt template, GPT-5 mini's raw response and `transformation.json` (source/output hashes, model, usage); `playbooks/r1bs4_compressed_v1_faithful/`: the rejected first draft, not evaluated
- `ladder_summary.json`: output of `../../scripts/small_model/analyze_ladder.py`
- `../../scripts/small_model/`: `compress_playbook.py` (step 4), `collect_small_model.py` (copies a finished run here and checks its launch arguments), `analyze_ladder.py` (ladder tables and paired comparisons)
- `../../patches/03-together-no-thinking.patch`: turns off thinking for the together provider

Not committed: `detailed_llm_logs/` (full prompts and responses).

## Reproduce (thinking off)

```bash
cd /path/to/ace-finer-work
git apply /path/to/ace-finer/patches/03-together-no-thinking.patch
git add llm.py && git commit -m "Apply capstone patch 03 (together: no thinking)"
grep -c enable_thinking llm.py   # 1

ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_empty \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_pb_bs4 \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20 \
  --initial_playbook_path /path/to/ace-finer/results/batch_size/bs4_sub500_noshuf/best_playbook.txt
```

The r1/bs4 ladder (run from the shared repo's `ace-finer` directory, one run at a time; repeat a run with a `_rep2` name):

```bash
export ACE_DIR=/path/to/ace-finer-work
Q="--mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B --json_mode --max_tokens 16384 --test_workers 20"
SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_r1bs4 $Q \
  --initial_playbook_path "$PWD/results/playbook_ablation/r1_bs4/original.txt"
SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_r1bs4_pruned $Q \
  --initial_playbook_path "$PWD/results/playbook_ablation/r1_bs4/pruned_used_only.txt"
SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_r1bs4_compressed $Q \
  --initial_playbook_path "$PWD/results/small_model/playbooks/r1bs4_compressed/playbook.txt"
# after each run finishes:
python3 scripts/small_model/collect_small_model.py qwen35_9b_nothink_r1bs4 --playbook results/playbook_ablation/r1_bs4/original.txt
# once all are collected:
python3 scripts/small_model/analyze_ladder.py
```

The compressed playbook is committed and should be reused, not regenerated (`compress_playbook.py` refuses to overwrite it).

`TOGETHER_API_KEY` goes in `ACE_DIR/.env`. `OPENAI_API_KEY` must also stay there, because `run_train.sh` checks for it. Use `git add llm.py`, not `git commit -a`, if your checkout has other local changes. Name further runs `qwen35_9b_nothink_<playbook>`.
