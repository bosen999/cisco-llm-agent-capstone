# ACE Experiment Results

## Reflection Round Ablation: Offline vs Online

| Mode    | Batch Size | Round | Final Test Accuracy |
| ------- | ---------: | ----: | ------------------: |
| Offline |          1 |     0 |              0.4475 |
| Offline |          1 |     1 |              0.5100 |
| Offline |          1 |     3 |              0.5600 |
| Online  |          1 |     0 |              0.4650 |
| Online  |          1 |     1 |              0.5770 |
| Online  |          1 |     3 |              0.5726 |

Key finding: Offline mode benefits from more reflection rounds (round=3 optimal). Online mode saturates at round=1 — additional rounds bring no further gain but increase cost and latency.

## Batch Size Ablation: Offline vs Online

| Mode    | Batch Size | Round | Accuracy | Notes |
| ------- | ---------: | ----: | -------: | ----- |
| Online  |          1 |     1 |   0.5770 | baseline |
| Online  |          4 |     1 |   0.5340 | larger batch hurts |
| Online  |          8 |     1 |   0.5290 | larger batch hurts |
| Offline |          1 |     1 |   0.5100 | baseline (Ginger) |
| Offline |          4 |     1 |   0.542* | partial (step 400/1000), val accuracy |

*Offline bs=4 interrupted at step 400/1000. Val accuracy at step 400 = 0.542, trending upward. Final test accuracy TBD.

Key finding: Batch distillation has opposite effects across modes. Online mode: larger batch size consistently hurts performance (bs=1 > bs=4 > bs=8). Offline mode: larger batch size appears to help (bs=4 val=0.542 vs bs=1 val=0.510), consistent with Agent-ToM paper findings. This suggests batch distillation is beneficial only when the learner can revisit training data (offline), but introduces noise in sequential online settings.

## Directory Index

| Directory | Mode | Batch Size | max_num_rounds | Notes |
|---|---|---|---|---|
| `full_data_eval_only` | eval_only | 1 | — | Full dataset, no playbook |
| `medium_batch_baseline` | eval_only | 1 | — | Medium subset |
| `mini_batch_offline` | offline | 1 | 3 | Mini subset |
| `medium_batch_offline` | offline | 1 | 3 | Medium subset |
| `medium_batch_online` | online | 1 | 3 | Medium subset (Ginger) |
| `online_rounds0` | online | 1 | 0 | Round ablation |
| `online_rounds1` | online | 1 | 1 | Round ablation |
| `online_rounds3` | online | 1 | 3 | Round ablation |
| `batch_ablation_online_bs4` | online | 4 | 1 | Batch size ablation |
| `batch_ablation_online_bs8` | online | 8 | 1 | Batch size ablation |
| `batch_ablation_offline_bs4` | offline | 4 | 1 | Batch size ablation (partial, step 400/1000) |

Offline round ablation (rounds 0/1/2/3/5) located in `../round_ablation_results/` (Ginger).
