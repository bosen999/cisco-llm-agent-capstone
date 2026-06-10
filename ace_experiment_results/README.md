# ACE Experiment Results

## Offline Mode — Baseline and Round Ablation

| Directory | Description |
|---|---|
| `full_data_eval_only` | Eval-only baseline, full dataset, no playbook |
| `medium_batch_baseline` | Eval-only baseline, medium subset |
| `medium_batch_offline` | Offline ACE, medium subset, max_num_rounds=3 |
| `medium_batch_online` | Online ACE, medium subset, max_num_rounds=3 |
| `mini_batch_offline` | Offline ACE, mini subset, max_num_rounds=3 |

## Offline Mode — Reflection Round Ablation (Ginger)

Located in `../round_ablation_results/`. Offline mode, max_num_rounds = 0, 1, 2, 3, 5.

## Online Mode — Reflection Round Ablation (Yuwei)

| Directory | max_num_rounds | Final Test Acc |
|---|---|---|
| `online_rounds0` | 0 | 0.465 |
| `online_rounds1` | 1 | 0.577 |
| `medium_batch_online` | 3 | 0.5325 |

Key finding: Online mode optimal reflection depth (round=1) differs from offline (round=3).
