# MetaClaw Experiment Results

This folder tracks experiments running the MetaClaw framework
(https://github.com/aiming-lab/MetaClaw) on MetaClaw-Bench-Small,
running in parallel with the team's ACE work in `ace_experiment_results/`.

The official MetaClaw repo is cloned outside this capstone repo to avoid
nested git issues. Local clone path:
`~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/`

---

## Headline Result (2026-05-07)

**o4-mini baseline on full 12-day MetaClaw-Bench-Small: 36.3% accuracy**
(22.1 / 61 questions correct, 8 min 22 sec runtime)

This number falls between the two baselines reported in the MetaClaw paper
(Table 1, Part I): Kimi-K2.5 = 21.4%, GPT-5.2 = 41.1%. With a smaller
reasoning model (o4-mini) we land in the middle of that range, which
suggests our pipeline is correctly configured.

| Run | Model | Days | Questions | Accuracy | Runtime |
|---|---|---|---|---|---|
| baseline_day01-03 | o4-mini | 3 | 15 | 34.4% | 2 min |
| baseline_small (full) | o4-mini | 12 | 61 | **36.3%** | 8 min 22 sec |

### Key finding: file_check tasks fail 100% of the time

Across all 12 days, the `passed` metric (file_check completion rate) is
**0.0000** every single day. The agent answers multi_choice questions
reasonably (~40% per day) but cannot complete a single file_check task
correctly. This directly mirrors the paper's Figure 3 finding:

> "Skills-only adaptation lifts multi-choice pass rates while leaving
> file-check completion flat"

The reason is the same as the paper describes: file_check tasks require
the agent to discover and apply implicit preference rules (e.g., ISO 8601
timestamps with `+08:00` offset, file naming conventions). Without
skill injection, the agent has no way to learn these rules between days,
so it fails identically every day.

This is exactly the gap that Skills mode (the next experiment) is
expected to close.

---

## Per-Day Results (baseline_small, 12 days)

| Day | Accuracy | passed (file_check) | Notes |
|---|---|---|---|
| day01 | 40.0% | 0.0% | P1 first encounter |
| day02 | 40.0% | 0.0% | P1 cross-domain transfer |
| day03 | 36.7% | 0.0% | P2 first encounter |
| day04 | **56.0%** | 0.0% | Highest day |
| day05 | 30.0% | 0.0% | P3 first encounter |
| day06 | 40.0% | 0.0% | |
| day07 | 33.3% | 0.0% | |
| day08 | 40.0% | 0.0% | |
| day09 | 36.7% | 0.0% | |
| day10 | 30.0% | 0.0% | |
| day11 | 33.3% | 0.0% | |
| day12 | **22.2%** | 0.0% | Lowest day; difficulty peaks |

Late-day decline (day11-12 drop) matches the paper's claim of monotonic
difficulty increase across days.

---

## Environment Setup

### Conda environment
- Name: `metaclaw`
- Python: 3.11.15
- Isolated from `base` (which is shared with ACE work)

### MetaClaw installation

```bash
cd ~/Desktop/Uchicago/"26 SP"/"capstone I"/MetaClaw
pip install -e ".[rl,evolve,embedding]"
pip install openai   # workaround: hardcoded import in api_server.py
```

Note: `pip install -e .` alone is documented as "skills_only minimal",
but the codebase has hardcoded `import torch` in `data_formatter.py`,
so the full `[rl,evolve,embedding]` extras are required even for
non-RL experiments. Filed mentally as upstream packaging inconsistency.

### Benchmark sub-package

```bash
cd benchmark
pip install -e .
```

Provides the `metaclaw-bench` CLI with subcommands:
`infer / scoring / report / run / check / clean`.

### OpenClaw CLI agent

MetaClaw-Bench is **not** a pure-API benchmark. It spawns OpenClaw CLI
agent subprocesses to interact with the LLM. OpenClaw must be installed
on the system PATH:

```bash
brew install node       # Node.js v25.9.0 (≥22.16 required)
npm install -g openclaw@latest    # OpenClaw 2026.5.7
openclaw --version      # verify
```

This is a major architectural difference from ACE, which runs everything
in-process via Python.

### LLM provider

- **OpenAI** (sk-proj key, used for headline results)
- **Tinker API key** (registered, kept for future RL experiments)
- **Gemini** (registered but unused — see "Path not taken" below)

### Configuration injected via environment variables

The `openclaw.json` config in the benchmark uses `${VAR}` placeholders
that are expanded at runtime:

```bash
export METACLAW_ROOT="/Users/tyw/.../MetaClaw"
export BENCHMARK_BASE_URL="https://api.openai.com/v1"
export BENCHMARK_API_KEY="$OPENAI_API_KEY"
export BENCHMARK_MODEL="o4-mini"
```

---

## Reproducing the headline result

```bash
# 1. Activate environment
conda activate metaclaw
cd ~/Desktop/Uchicago/"26 SP"/"capstone I"/MetaClaw

# 2. Load credentials and set benchmark variables
export $(grep -v '^#' .env | xargs)
export METACLAW_ROOT="$(pwd)"
export BENCHMARK_BASE_URL="https://api.openai.com/v1"
export BENCHMARK_API_KEY="$OPENAI_API_KEY"
export BENCHMARK_MODEL="o4-mini"

# 3. Validate dataset (zero-cost)
metaclaw-bench check -p benchmark/data/metaclaw-bench-small/all_tests.json

# 4. Run baseline (8-9 min, ~$0.05)
metaclaw-bench run \
  -i benchmark/data/metaclaw-bench-small/all_tests.json \
  -o ../cisco-llm-agent-capstone/metaclaw_experiment_results/runs/baseline_small \
  -w 2 \
  -n 1
```

---

## Comparison with team ACE work

Designed in parallel structure to teammate's ACE experiments
(`ace_experiment_results/`):

| ACE mode | MetaClaw equivalent | Status |
|---|---|---|
| `eval_only` (model only) | baseline_run.py (no proxy) | ✅ done (this folder) |
| `offline` (playbook trained) | skills_only_run.py (proxy + skills) | TBD next |
| `online` (streaming) | skills_only with state persistence | TBD next |
| (no ACE analog) | rl_run.py (Tinker LoRA training) | deferred — needs Tinker quota |

---

## Path not taken: Gemini

Initial attempt used Gemini (`gemini-flash-lite-latest`, free tier) as
the LLM provider. The `metaclaw-bench` infer step failed with mixed
errors:
- `429 Rate limit reached` — Gemini free tier RPM caps too aggressive
  for benchmark's parallel workers
- `400 status code (no body)` — Gemini's OpenAI-compatible layer rejected
  some OpenClaw request shapes (root cause not investigated)

Switched to OpenAI. First attempt with `gpt-4o-mini` failed with:
- `400 Unrecognized request argument supplied: reasoning_effort`

The MetaClaw-Bench config in `data/metaclaw-bench-small/openclaw_cfg/openclaw.json`
hardcodes `"reasoning": true` per model, which causes OpenClaw to add the
`reasoning_effort` parameter to every request. `gpt-4o-mini` is not a
reasoning model and rejects this parameter.

Switched to `o4-mini` (a reasoning model) — this works, and produces the
results above.

**Implication for future model selection**: any non-reasoning model
requires editing the `openclaw_cfg/openclaw.json` file to set
`"reasoning": false`, OR using a reasoning model. Reasoning models are
~7x more expensive per token but stay within OpenClaw config defaults.

---

## Cost so far

OpenAI dashboard reports approximately $0.05-0.15 spent across all
baseline runs (~4 attempts). Gemini and Tinker free tiers used no
billable quota.

---

## Next Steps

### Immediate (next session)
1. Run **skills mode** (`benchmark/scripts/skills_only_run.py`) on the same
   12-day dataset for direct comparison. Hypothesis: file_check passed
   metric should rise above 0% as the agent learns ISO 8601 / file naming
   rules from earlier-day failures.
2. Plot per-day accuracy curves (baseline vs. skills) to look for the
   "mid-phase advantage" reported in MetaClaw paper Figure 2.

### Medium-term (1-2 weeks)
3. Try memory mode (`memory_run.py`) for completeness.
4. If skills mode confirms the paper's pattern, consider extending to
   the full `metaclaw-bench` (not -small) dataset for higher-fidelity
   comparison with Table 1.

### Stretch (deferred)
5. RL mode (`rl_run.py`) requires:
   - Tinker quota (have free key, untested for actual training)
   - PRM model
   - Significant time per training run (paper reports 5-day RL training)
   - Currently low priority unless skills experiments suggest the
     additional gain is worth the cost.

---

## Open questions for Nesreen

1. **Direction**: continue MetaClaw + ACE in parallel, or pick one for the
   paper? Last meeting: "we should pick one direction and go deep". Do we
   pick now, or after one more week of exploration?
2. **Provider for cross-comparison**: ACE results use `gpt-4o-mini`, MetaClaw
   results here use `o4-mini`. Is this fair? Should we re-run ACE with o4-mini,
   or re-run MetaClaw with `reasoning: false` + gpt-4o-mini?
3. **RL mode**: worth investing time? Paper's RL gains are large but require
   significant infrastructure. Skip for the capstone scope?
4. **OpenAI key**: I used Bosen's (~$0.10 spent). What's the team budget for
   experimentation?

---

## File Layout

```
metaclaw_experiment_results/
├── README.md                          # this file
├── runs/
│   ├── baseline_day01-03/             # 3-day pilot run (34.4%)
│   │   ├── report.md
│   │   ├── report.json
│   │   └── day0X/                     # per-day raw results
│   ├── baseline_small/
│   │   ├── run_20260507_215850/       # earliest attempt (Gemini, partial)
│   │   ├── run_20260507_221118/       # gpt-4o-mini failure (reasoning_effort)
│   │   ├── run_20260507_222109/       # second gpt-4o-mini failure
│   │   └── run_20260507_223251/       # ⭐ headline result (o4-mini, 36.3%)
│   └── baseline_small.log             # full run log of headline
└── notes/                             # debug logs, decisions
```
