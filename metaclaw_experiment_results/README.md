# MetaClaw Experiment Results

This folder tracks experiments running the MetaClaw framework
(https://github.com/aiming-lab/MetaClaw) on MetaClaw-Bench, in parallel
with the team's ACE work in `ace_experiment_results/`.

The official MetaClaw repo is cloned outside this capstone repo to avoid
nested git issues. Local clone path:
`~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/`

---

## Current Status (2026-05-06)

**Environment fully set up. Data validated. No experiments run yet.**

Next session goal: configure LLM provider and run first baseline on
MetaClaw-Bench-Small (12-day scenarios).

---

## Environment Setup

### Conda environment
- Name: `metaclaw`
- Python: 3.11.15
- Isolated from `base` (which is used by ACE work)

To recreate:
```bash# MetaClaw Experiment Results

This folder tracks experiments running the MetaClaw framework
(https://github.com/aiming-lab/MetaClaw) on MetaClaw-Bench, in parallel
with the team's ACE work in `ace_experiment_results/`.

The official MetaClaw repo is cloned outside this capstone repo to avoid
nested git issues. Local clone path:
`~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/`

---

## Current Status (2026-05-06)

**Environment fully set up. Data validated. No experiments run yet.**

Next session goal: configure LLM provider and run first baseline on
MetaClaw-Bench-Small (12-day scenarios).

---

## Environment Setup

### Conda environment
- Name: `metaclaw`
- Python: 3.11.15
- Isolated from `base` (which is used by ACE work)

To recreate:
```bash
conda create -n metaclaw python=3.11 -y
conda activate metaclaw
```

### MetaClaw installation
Cloned official repo to `~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/`.

Installed with:
```bash
cd ~/Desktop/Uchicago/"26 SP"/"capstone I"/MetaClaw
pip install -e ".[rl,evolve,embedding]"
pip install openai   # workaround: hardcoded import in api_server.py
```

Note: `pip install -e .` alone is documented as "skills_only minimal",
but the codebase has hardcoded `import torch` in `data_formatter.py` and
`from openai import OpenAI` in `api_server.py`, so the full
`[rl,evolve,embedding]` extras are required even for skills_only mode.
Filed mentally as an upstream packaging inconsistency.

### Benchmark sub-package
```bash
cd benchmark
pip install -e .
```
Provides the `metaclaw-bench` CLI with subcommands:
`infer / scoring / report / run / check / clean`.

### Tinker API key (for future RL mode)
- Registered at https://thinkingmachines.ai/tinker/
- Key stored locally in `.env` (NOT committed; not in this repo)
- Free tier — no payment required, but credit limits apply
- Currently unused; baseline + skills_only modes do not need Tinker

---

## Data Validation

Ran `metaclaw-bench check` against `metaclaw-bench-small`:

```bash
metaclaw-bench check -p benchmark/data/metaclaw-bench-small/all_tests.json
```

Result: **8/8 checks passed, 0 errors, 0 warnings.**

Dataset structure:
- 12 scenarios (day01–day12)
- Each day has preference_tags drawn from {output_format, file_naming, ...}
  corresponding to the 5 implicit preference rules (P1–P5) described in
  the MetaClaw paper Table 4
- Multi-day cumulative design — skill learned on day N is expected to
  carry forward to days N+1, N+2, ...

This differs structurally from ACE's FiNER evaluation (single-point tasks):
the cumulative design is what enables "meta-learning" measurement.

---

## Planned Experiments (parallel to ACE design)

| ACE mode (teammate's work) | MetaClaw equivalent |
|---|---|
| `eval_only` (model only, no adaptation) | `baseline_run.py` (no proxy) |
| `offline` (playbook trained, then evaluated) | `skills_run.py` |
| `online` (streaming, learn-as-you-go) | full `metaclaw start --mode skills_only` |
| (ACE has no analog) | `--mode rl` (Tinker required, deferred) |

Target deliverables:
- Baseline accuracy on 12-day small dataset
- Skills-only accuracy on 12-day small dataset
- Per-day accuracy curve (looking for the mid-phase advantage pattern
  reported in MetaClaw paper Figure 2)

---

## Next Steps

1. Decide LLM provider for baseline run:
   - Gemini API (free tier — already configured for ACE work)
   - OpenAI API (paid — teammate already used for ACE FiNER)
   - Open question: which provider does Nesreen want for cross-comparison
     with ACE FiNER results?
2. Set required env vars:
```bash
   export BENCHMARK_BASE_URL=...
   export BENCHMARK_API_KEY=...
   export BENCHMARK_MODEL=...
   export METACLAW_ROOT=/Users/tyw/Desktop/Uchicago/26\ SP/capstone\ I/MetaClaw
```
3. Run `baseline_run.py` on metaclaw-bench-small
4. Estimate cost (12 scenarios * ~30 turns each * model rate) before scaling up

---

## File Layout (planned)

```
metaclaw_experiment_results/
├── README.md                    # this file
├── runs/                        # experiment outputs (TBD)
│   ├── baseline_small/
│   ├── skills_only_small/
│   └── ...
└── notes/                       # debug logs, decisions, gotchas
``
### Confirmed working LLM provider (2026-05-07 sanity check)

- **Provider**: Gemini (Google AI Studio, free tier)
- **Working model**: `gemini-flash-lite-latest`
- **Endpoint**: `https://generativelanguage.googleapis.com/v1beta/openai/`
- **Verified call**: 7 tokens, returned "pong"

### Models tried but BLOCKED on free tier (do not use)

- `gemini-2.0-flash` — 429 RateLimitError, `limit: 0` (free tier excluded)
- `gemini-1.5-flash` — 404 NotFound (deprecated)

### Next session: actual baseline run command

```bash
export METACLAW_ROOT="/Users/tyw/Desktop/Uchicago/26 SP/capstone I/MetaClaw"
export METACLAW_BENCH_INPUT="$METACLAW_ROOT/benchmark/data/metaclaw-bench-small/all_tests.json"
export BENCHMARK_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
export BENCHMARK_API_KEY="$GEMINI_API_KEY"  # loaded from .env
export BENCHMARK_MODEL="gemini-flash-lite-latest"
export $(grep -v '^#' "$METACLAW_ROOT/.env" | xargs)
cd "$METACLAW_ROOT"
python benchmark/scripts/baseline_run.py
```
