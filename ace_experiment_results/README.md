# ACE Experiment Results

This folder contains ACE experiment outputs for the FiNER task, including baseline runs, offline ACE runs, and online reflection-round ablation runs.

## Reflection Round Ablation: Offline vs Online Selected Results

| Mode | max_num_rounds | Final Test Accuracy |
|---|---:|---:|
| Offline | 0 | 0.4475 |
| Offline | 1 | 0.5100 |
| Offline | 3 | 0.5600 |
| Online | 0 | 0.4650 |
| Online | 1 | 0.5770 |
| Online | 3 | 0.5325 |

The offline rows above show selected rounds for direct comparison with the available online runs. The full offline ablation includes rounds 0, 1, 2, 3, and 5, and is stored in `../round_ablation_results/`.

**Key finding:** Offline mode generally benefits from more reflection rounds, while online mode peaks at round=1 among the tested settings. This suggests that the optimal reflection depth differs between offline and online ACE settings.

## Directory Index

| Directory | Mode | max_num_rounds | Notes |
|---|---|---:|---|
| `full_data_eval_only` | eval_only | — | Full dataset baseline, no playbook |
| `medium_batch_baseline` | eval_only | — | Medium subset baseline, no playbook |
| `mini_batch_offline` | offline | 3 | Mini subset offline ACE run |
| `medium_batch_offline` | offline | 3 | Medium subset offline ACE run |
| `medium_batch_online` | online | 3 | Medium subset online ACE run |
| `online_rounds0` | online | 0 | Online reflection-round ablation |
| `online_rounds1` | online | 1 | Online reflection-round ablation |

## Notes

- `medium_batch_online` is used as the online round=3 comparison point.
- `online_rounds0` and `online_rounds1` were added to extend the online reflection-round ablation.
- Offline round ablation results for rounds 0, 1, 2, 3, and 5 are located in `../round_ablation_results/`.
- The online runs use the same task and model family as the existing ACE FiNER experiments, with `gpt-4o-mini` as generator, reflector, and curator.
