# ACE-AppWorld setup notes (macOS, Python 3.11)

Tested Oct 27, 2026 on `ace-agent/ace-appworld` @ `928e868`. Eval-only run of 24 test_normal tasks works end to end.

## 1. Install (copy in order)

```bash
git lfs install                      # needed: apps/tasks are stored as LFS bundles
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld
cd ace-appworld
git lfs pull                         # in case git-lfs was installed after cloning

python3.11 -m venv .venv
source .venv/bin/activate

python -m pip install -e .
python -m pip install -e "experiments[simplified]"

# pip pulls versions that are too new; pin these back (this is the fix for the conflicts)
python -m pip install \
  "openai>=1.74,<2" \
  "httpx>=0.27,<0.28" \
  "litellm>=1.74,<1.79" \
  "pydantic>=2.10.1,<2.12" \
  "click<8.2" \
  "together>=1.5.5,<1.6" \
  "huggingface-hub<1.0"
python -m pip check                  # should say: No broken requirements found.

export APPWORLD_PROJECT_PATH="$(pwd)"
python -m appworld.cli install --repo
python -m appworld.cli download data
```

## 2. Why each pin

| Package | Pin | Error without it |
|---|---|---|
| openai | `<2` | appworld requires openai 1.x; `experiments` pulls 2.x |
| httpx | `<0.28` | appworld requires 0.27.x |
| litellm | `<1.79` | litellm ≥ 1.79 requires openai ≥ 2 |
| pydantic | `<2.12` | `TypeError: match_type() takes 2 positional arguments but 3 were given` (appworld patches a pydantic internal that changed in 2.12) |
| click | `<8.2` | `TypeError: Secondary flag is not valid for non-boolean flag` (typer 0.12 vs new click) |
| together | `<1.6` | together 1.6 requires pydantic ≥ 2.14 |
| huggingface-hub | `<1.0` | hub 1.x requires click ≥ 8.4 (only a pip warning) |

## 3. Bug fix in `experiments/code/ace/run.py`

Eval-only runs (and adaptation with `batch_size = 1`) crash with
`TypeError: Agent.solve_tasks() got an unexpected keyword argument 'batch_size'`.
Replace the final `agent.solve_tasks(...)` call (around line 109) with:

```python
    solve_kwargs = dict(
        task_ids=task_ids,
        experiment_name=experiment_name,
        num_processes=num_processes,
        process_index=process_index,
    )
    if run_type == "ace-adaptation" and batch_size > 1:
        solve_kwargs["batch_size"] = batch_size
    agent.solve_tasks(**solve_kwargs)
```

## 4. Other gotchas

- Use `python -m appworld.cli run …` / `python -m appworld.cli evaluate …` inside the venv. If another Python on the machine has `appworld` installed, the bare `appworld` command can call that one instead.
- Shared 24-task test set: `head -24 data/datasets/test_normal.txt > data/datasets/test_24.txt`, set `"dataset": "test_24"` in the config, and evaluate with `python -m appworld.cli evaluate <config> test_24` (evaluating with `test_normal` scores all 168 tasks).
- Caching is on by default (`use_cache: true`): re-running a config returns cached answers. For a new seed, change `seed` and set `use_cache: false`.
- GPT-5 mini (tested 2026-10-28 via OpenRouter, eval only): it is a reasoning model and only accepts default sampling settings. A model config with just `name`, `provider`, `seed`, `use_cache`, `retry_after_n_seconds`, and `max_retries` works (no `temperature`, `stop`, `logprobs`, or penalty fields); see `gpt5mini_noplaybook_eval.jsonnet`. Training runs with GPT-5 mini as Reflector/Curator are not tested here.
