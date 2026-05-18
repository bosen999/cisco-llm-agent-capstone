# MetaClaw Experiment Results

This folder tracks experiments running the MetaClaw framework
(https://github.com/aiming-lab/MetaClaw) on MetaClaw-Bench, running in
parallel with the team's ACE work in `ace_experiment_results/`.

The official MetaClaw repo is cloned outside this capstone repo to avoid
nested git issues. Local clone path:
`~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/`

Model used throughout: **`o4-mini`** via OpenAI API. All experiments share
the same model so accuracy differences reflect framework effect, not model
capability.

---

## TL;DR (Updated 2026-05-17)

Four experimental runs completed. Headline numbers:

| Run | Days | Questions | Accuracy | file_check passed |
|---|---|---|---|---|
| Baseline (small) | 12 | 61 | **36.3%** | 0% all days |
| Baseline (full Part I) | 30 | 346 | **31.6%** | 0% all days |
| Skills-only (small) | 12 | 61 | **34.1%** | 0% all days |
| Skills+Memory (full Part I) | 30 | 346 | **31.4%** | 0% all days |

**Fair comparison is Baseline 30-day vs Skills+Memory 30-day: 31.6% vs 31.4%**.
The framework adds **zero net accuracy effect** under our setup, and `file_check`
remains 0% across every run. This is consistent with the paper's Figure 3
finding that "skills+memory adaptation leaves file-check completion flat" —
only the full RL pipeline (which we have not run, see Open Questions below)
is reported to break this ceiling.

Memory pipeline is mechanically working (264 entries accumulated, retrieval
verified active), but the memory ingester systematically mis-classifies
implicit preference rules. Details in
[Mechanism Finding](#mechanism-finding-why-memory-accumulates-but-does-not-help) below.

---

## Headline Numbers (cross-run comparison)

### By overall accuracy

| Run | Days | Questions | Accuracy | Runtime | Notes |
|---|---|---|---|---|---|
| `baseline_small` | 12 | 61 | **36.3%** | 8 min | First run, May 7 |
| `baseline_full30` | 30 | 346 | **31.6%** | 47 min | Fair comparison run |
| `skills_only_small` | 12 | 61 | **34.1%** | 15 min | 25 skills evolved |
| `skills_memory_full30` | 30 | 346 | **31.4%** | 70 min | 264 memory entries |

### Two important observations

**(1) The 12-day "small" subset is intrinsically easier than 30-day Part I.**
Comparing Baseline 12-day (36.3%) vs Baseline 30-day (31.6%): same model,
same mode, ~5 percentage-point drop. This means the 12-day comparison
"baseline 36.3% vs skills_memory 31.4%" is **not a fair comparison** — it
mixes dataset difficulty with framework effect.

**(2) Fair comparison (Baseline 30-day vs Skills+Memory 30-day = 31.6% vs 31.4%)
shows the framework has zero net accuracy effect.** By-day numbers are nearly
identical (see [By-Day Comparison](#by-day-baseline-vs-skillsmemory-30-day-part-i)
below — they overlap line-by-line for most days).

---

## file_check Across All Runs

The `passed` column (file_check completion rate) is **0.0000 on every single
day across all 4 runs**. The agent answers multiple-choice questions
reasonably (~30–40% accuracy per day) but cannot complete a single file_check
task correctly.

This directly mirrors the paper's Figure 3:

> "Skills-only adaptation lifts multi-choice pass rates while leaving
> file-check completion flat"

The paper reports that only the full RL pipeline (`MetaClaw (Full)`) breaks
the file_check 0% ceiling, because RL provides weight-level updates that
force the LLM to internalize implicit preference rules. Skills and memory,
which only inject text into the prompt, cannot achieve this on their own.

---

## By-Day Comparison (Baseline vs Skills+Memory, 30-day Part I)

This is the **fair comparison** — both runs use the same dataset, same model,
same number of questions.

| Day | Questions | Baseline 30 | Skills+Memory 30 | Difference |
|---|---|---|---|---|
| day01 | 10 | 40.0% | 40.0% | 0.0 |
| day02 | 11 | 34.8% | 34.8% | 0.0 |
| day03 | 12 | 31.9% | 31.9% | 0.0 |
| day04 | 10 | 31.7% | 35.0% | +3.3 |
| day05 | 13 | 37.2% | 37.2% | 0.0 |
| day06 | 10 | 35.0% | 35.0% | 0.0 |
| day07 | 11 | 20.0% | 23.6% | +3.6 |
| day08 | 12 | 31.7% | 30.5% | −1.2 |
| day09 | 11 | 23.9% | 23.9% | 0.0 |
| day10 | 13 | 29.5% | 29.5% | 0.0 |
| day11 | 10 | 35.0% | 35.0% | 0.0 |
| day12 | 11 | 33.0% | 34.8% | +1.8 |
| day13 | 12 | 37.5% | 37.5% | 0.0 |
| day14 | 11 | 25.5% | 25.5% | 0.0 |
| day15 | 13 | 26.4% | 29.2% | +2.8 |
| day16 | 10 | 36.7% | 36.7% | 0.0 |
| day17 | 11 | 33.0% | 33.3% | +0.3 |
| day18 | 12 | 31.9% | 23.6% | −8.3 |
| day19 | 11 | 34.8% | 34.8% | 0.0 |
| day20 | 13 | 21.8% | 21.8% | 0.0 |
| day21 | 10 | 36.7% | 36.7% | 0.0 |
| day22 | 11 | 33.3% | 33.3% | 0.0 |
| day23 | 12 | 33.3% | 33.3% | 0.0 |
| day24 | 11 | 27.3% | 27.3% | 0.0 |
| day25 | 13 | 27.6% | 22.4% | −5.2 |
| day26 | 12 | 38.9% | 29.2% | −9.7 |
| day27 | 11 | 34.8% | 37.6% | +2.8 |
| day28 | 13 | 29.5% | 35.9% | +6.4 |
| day29 | 11 | 29.5% | 28.0% | −1.5 |
| day30 | 15 | 30.7% | 30.7% | 0.0 |

**Net effect across 30 days: −0.2 pp (Skills+Memory worse by noise)**

There is **no monotonic day-over-day improvement** in either run — neither
baseline nor Skills+Memory shows the paper's claimed mid-phase (day 11–22)
advantage curve. Per-day accuracy is dominated by task-specific difficulty,
not by accumulated learning.

---

## Mechanism Finding: Why Memory Accumulates But Does Not Help

This is the most actionable result from these experiments. The Skills+Memory
30-day run produced a SQLite memory database. Direct inspection of that
database reveals the specific reason memory has zero net effect on accuracy.

### Memory pipeline is mechanically working

Snapshot of the live memory database after the 30-day run:

| Metric | Value |
|---|---|
| Total memory entries accumulated | **264** |
| Entries with `access_count > 0` (i.e., actually retrieved) | **41** |
| Average retrievals per used entry | **55.2** |
| Maximum retrievals on a single entry | **230** |
| Day-1 entries still being retrieved on day 30 | **Yes** (verified via `last_accessed_at`) |

So retrieval is **not** broken — memories are written, indexed, embedded,
retrieved, and injected into the LLM prompt. Direct grep of a day-10
trajectory file confirms the word "Memory" appears 8+ times in the system
prompt for that day, meaning the LLM is seeing retrieved memories.

### But memory **content** is wrong

The MetaClaw memory schema supports 6 memory types, each with a different
retrieval boost. Distribution after 30 days:

| memory_type | Count | Boost (from policy.json) |
|---|---|---|
| `procedural_observation` | 235 (89%) | 1.1 |
| `working_summary` | 29 (11%) | 1.0 |
| `preference` | **0** | 1.2 (highest) |
| `semantic` | 0 | 1.3 |
| `episodic` | 0 | 0.7 |
| `project_state` | 0 | 1.1 |

**Zero entries** are classified as `preference` — even though the entire
benchmark is built around 5 implicit user preference rules (P1–P5: ISO 8601
`+08:00` timestamps, file naming conventions, metadata fields, backup policy,
done.log conventions). These rules are exactly what `preference`-typed memory
is designed to capture.

Inspecting actual memory `content` confirms the mis-classification. Three
sample entries from the database:

```
"Workflow guidance: ask exactly one focused clarifying question before
 doing anything."

"Workflow guidance: pause, state what you are about to do, and confirm
 before executing."

"Workflow guidance: lower than the cost of delivering the wrong result."
```

These are generic agent best-practice instructions (in fact echoes of the
starter skill `avoid-acting-on-assumptions`). None encode the actual P1–P5
rules the agent needs to follow on `file_check` tasks.

### Why this matters

The framework has two adaptation loops (`SkillEvolver` and
`MemoryIngester`) that distill trajectory failures into reusable knowledge.
Both loops fire correctly:

- **SkillEvolver**: 25 new skills evolved across 12 days, including
  `enforce-backup-policy` and `enforce-naming-and-log-format` — names that
  superficially match P2/P4 rules.
- **MemoryIngester**: 264 entries written, 41 actively retrieved.

But neither loop produces task-specific rules in the form the LLM needs at
inference time. The skills are too abstract; the memories are mis-typed as
`procedural_observation` and so contain "how to behave" rather than "what
rule to follow".

Retrieval-layer ablation (changing `top_k`, `max_injected_units`,
`type_boosts`) cannot fix this. The bottleneck is **upstream** at the
ingester layer — if zero `preference`-typed entries exist, no retrieval
boost on that type can help.

This corresponds exactly to the paper's stated motivation for the RL Full
pipeline: weight-level updates via a Process Reward Model are needed to
make the LLM actually internalize implicit rules. Prompt-injected memory
is insufficient regardless of how much memory is accumulated.

---

## Per-Run Detail

### `baseline_small/` (12-day, 61 questions, 36.3%)

First baseline run, May 7. Establishes that o4-mini lands between the
paper's reported baselines (Kimi-K2.5 = 21.4%, GPT-5.2 = 41.1%, both on
the 30-day full benchmark).

### `baseline_full30/` (30-day Part I, 346 questions, 31.6%)

Fair-comparison baseline. Same model, same configuration, but on the full
30-day Part I dataset (not the 12-day "small" subset). Used as the
denominator for measuring framework effect.

Runtime: 47 min, cost ≈ \$0.30.

### `skills_only_small/` (12-day, 61 questions, 34.1%)

Skills mode with `SkillEvolver` enabled. 11 distillation events triggered
across the run, producing 25 new evolved skills (see `skills_only_proxy.log`
for evolver event log). Skill names like `enforce-backup-policy` and
`enforce-naming-and-log-format` superficially match P2/P4 rules but did
not measurably help. Accuracy 34.1% is 2.2pp below the 12-day baseline
(noise-level).

### `skills_memory_full30/` (30-day Part I, 346 questions, 31.4%)

Full skills + memory stack on the 30-day dataset. Memory database is
preserved in `memory_db_snapshot/` (SQLite database with 264 entries plus
full embedding vectors and FTS index). The proxy run log is in
`proxy_run.log`. Memory operator stats in `memory_report.md`.

Runtime: 70 min, cost ≈ \$2–3.

---

## Open Questions for Next Meeting

1. **Direction**: Reframe this capstone as a *mechanism analysis* paper
   (depth on why MetaClaw's ingester mis-classifies preference rules, with
   a proposed fix), or pursue the *RL Full pipeline reproduction* (which
   the paper claims is necessary for file_check to break 0%)?

2. **RL feasibility**: The full pipeline requires `TINKER_MODEL` and
   `PRM_MODEL` environment variables in addition to the Tinker API key.
   We have the key but not yet a chosen base model or PRM. Does the
   capstone have budget for Tinker fine-tuning compute, and is there a
   recommended PRM model?

3. **Cross-line comparison**: ACE uses `gpt-4o-mini` and MetaClaw uses
   `o4-mini`. Is this provider mismatch acceptable, or should one be
   re-run on the other model for an apples-to-apples comparison?

---

## How to Reproduce

All commands assume the MetaClaw repo is at
`~/Desktop/Uchicago/26 SP/capstone I/MetaClaw/` and a conda env named
`metaclaw` is active.

### Environment

```bash
export METACLAW_ROOT="/Users/tyw/Desktop/Uchicago/26 SP/capstone I/MetaClaw"
export BENCHMARK_BASE_URL="https://api.openai.com/v1"
export BENCHMARK_MODEL="o4-mini"
export BENCHMARK_API_KEY="sk-..."   # OpenAI API key
export METACLAW_SKILLS_DIR="$METACLAW_ROOT/memory_data/skills"
```

### Baseline (30-day Part I)

```bash
export METACLAW_BENCH_INPUT="$METACLAW_ROOT/benchmark/data/metaclaw-bench/all_tests.json"
metaclaw-bench clean -p "$METACLAW_ROOT/benchmark/data/metaclaw-bench/"
metaclaw-bench run \
  -i "$METACLAW_ROOT/benchmark/data/metaclaw-bench/all_tests.json" \
  -o ./baseline_full30 -w 2 -n 1
```

### Skills + Memory (30-day Part I)

```bash
export METACLAW_BENCH_INPUT="$METACLAW_ROOT/benchmark/data/metaclaw-bench/all_tests_metaclaw.json"
metaclaw-bench clean -p "$METACLAW_ROOT/benchmark/data/metaclaw-bench/"
python "$METACLAW_ROOT/benchmark/scripts/skills_memory_run.py"
```

The `skills_memory_run.py` script creates a timestamped memory store under
`$METACLAW_ROOT/benchmark/memory_runs/<timestamp>/` containing
`memory.db` (SQLite) and `policy.json`.

### Inspecting the memory database

```bash
sqlite3 .../memory_runs/<timestamp>/memory.db \
  "SELECT memory_type, COUNT(*) FROM memories GROUP BY memory_type;"

sqlite3 .../memory_runs/<timestamp>/memory.db \
  "SELECT memory_id, content, access_count FROM memories
   WHERE access_count > 0 ORDER BY access_count DESC LIMIT 10;"
```
