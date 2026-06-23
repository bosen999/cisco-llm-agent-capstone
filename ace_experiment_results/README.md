# ACE Experiment Results

## Reflection Round Ablation: Offline vs Online

| Mode    | Round | Final Test Accuracy |
| ------- | ----: | ------------------: |
| Offline |     0 |              0.4475 |
| Offline |     1 |              0.5100 |
| Offline |     3 |              0.5600 |
| Online  |     0 |              0.4650 |
| Online  |     1 |              0.5770 |
| Online  |     3 |              0.5726 |

Key finding: Offline mode benefits from more reflection rounds (round=3 optimal). Online mode saturates at round=1 — additional rounds bring no further gain but increase cost and latency.

## Directory Index

| Directory | Mode | max_num_rounds | Notes |
|---|---|---|---|
| `full_data_eval_only` | eval_only | — | Full dataset, no playbook |
| `medium_batch_baseline` | eval_only | — | Medium subset |
| `mini_batch_offline` | offline | 3 | Mini subset |
| `medium_batch_offline` | offline | 3 | Medium subset |
| `medium_batch_online` | online | 3 | Medium subset (Ginger) |
| `online_rounds0` | online | 0 | Round ablation |
| `online_rounds1` | online | 1 | Round ablation |
| `online_rounds3` | online | 3 | Round ablation (rerun with same config) |

Offline round ablation (rounds 0/1/2/3/5) located in `../round_ablation_results/` (Ginger).
