---
title: "Small-Model Feasibility (Part 3, Step 1)"
subtitle: "Zimo Jiang · Oct 27, 2026"
---

## Result

This is an early feasibility check for Part 3, done during the dry-run week so that we can swap models in time if needed. The full transfer ladder still runs Nov 16–29 as planned.

The open-source model **Qwen3-30B-A3B-Instruct-2507** reaches **45.8% TGC and 25.0% SGC** on 24 AppWorld test-normal tasks with **no playbook**. That is well above floor, so this model is usable for the Part 3 transfer ladder.

| Run | Tasks | TGC | SGC | Wall-clock | API cost |
|---|---|---|---|---|---|
| No playbook (aggregate) | 24 (8 scenarios) | **45.8** | **25.0** | 22.3 min | ≈ $0.45 |
| Difficulty 1 | | 44.4 | 33.3 | | |
| Difficulty 2 | | 50.0 | 25.0 | | |
| Difficulty 3 | | 33.3 | 0.0 | | |

Cost covers both the 3-task smoke test and the 24-task run (408 requests, 4.62M tokens, 70% provider cache hit, ≈ $0.10 per 1M tokens). TGC 45.8 = 11 of 24 tasks; SGC 25.0 = 2 of 8 scenarios.

## Setup

| Item | Value |
|---|---|
| Model | `qwen/qwen3-30b-a3b-instruct-2507` (30B total, ~3B active, MoE; instruct / non-thinking) |
| Provider | OpenRouter, via the code's `openai` provider (`OPENAI_BASE_URL=https://openrouter.ai/api/v1`) |
| Run date | 2026-10-27 |
| Code | `ace-agent/ace-appworld` @ `928e868` (Jul 24, 2026), one local bug fix (below) |
| Mode | `ace-evaluation` (eval only), ReAct generator prompt, **empty playbook file** |
| Decoding | temperature 0, seed 100, max 40 steps per task |
| Test tasks | `test_24` = first 24 task IDs of `test_normal` (8 scenarios × 3 tasks) |
| Seeds | 1 |

## Why this model

- Open-source and runnable by the team today through an API (no GPU needed), and small enough (~3B active) to also run locally on one 24 GB GPU if needed.
- 8B-class models score about 3–5% TGC on AppWorld test-normal in published work (Qwen3-8B), which would be at floor on 24 tasks. A ~30B MoE avoids that.
- Long context: the generator prompt alone is ~27 KB, plus up to 40 steps of interaction history.
- Non-thinking instruct variant, so `<think>` text does not break code-block parsing.

## Caveats

- Only 24 tasks and 1 seed; one task changes TGC by about 4 points.
- The task list is the first 24 of test-normal. If the team fixes a different 24-task list, this run must be repeated on it.
- 45.8% is high for a "small" model. That leaves room for a playbook to help or hurt, but the gap to GPT-5 mini may be small; the anchor GPT-5 mini eval on the same 24 tasks is needed to know.
