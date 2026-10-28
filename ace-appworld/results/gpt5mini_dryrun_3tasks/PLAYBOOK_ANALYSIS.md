# ACE-AppWorld Playbook Analysis — Structure, Quality & Bullet Tracking

**Cisco AI Research Capstone · October 28, 2026**  
**Scope:** Ginger's GPT-5-mini, three-training-task ACE-AppWorld dry run.  
**Status:** Static source-backed audit, not a held-out evaluation or a causal usefulness study.

> **Interpretation:** Rule-quality judgments below are manual review hypotheses. No individual rule has been experimentally shown to help or harm task completion.

## Executive summary

- **Initial:** 8 bullets; **final:** 21; **added:** 13; **retained unchanged:** 8; **deleted among initial entries:** 0.
- All 21 final bullet IDs are unique. No exact duplicate rule text was identified among the 13 additions.
- New instructions cluster around API/schema validation, endpoint discovery, metric probing, notes parsing, verification, and retry handling.
- Four **candidate semantic-overlap clusters** warrant human review; similarity does not prove redundancy.
- The archived playbook has **no persisted helpful/harmful counters**. Sanitized LLM logs preserve cost/tokens but omit responses and rule references. Bullet usage and feedback cannot be reconstructed from these archives.
- All three training tasks passed correctness and no-unintended-changes checks. These outcomes **do not measure each bullet's value**.

## 1. Experiment evidence

Source artifacts in this folder: [README](README.md), [final playbook](final_playbook.txt), [summary](summary.json), [sanitized logs](logs/), and [task evaluation reports](tasks/). The original input is [appworld_initial_playbook.txt](../../playbooks/appworld_initial_playbook.txt). See the [project progress tracker](../../ACE-AppWorld%20Progress%20Tracker.md) for Ginger's logging findings.

| Training task | Answer correctness | No unintended changes | LLM call records |
|---|---|---|---:|
| `82e2fac_1` | Pass | Pass | 3 |
| `82e2fac_2` | Pass | Pass | 7 |
| `82e2fac_3` | Pass | Pass | 3 |
| **Total** | **3/3** | **3/3** | **13** |

### Playbook growth (GitHub-rendered diagram)

```mermaid
flowchart LR
    A["Initial playbook<br/>8 bullets"] --> B["Three-task adaptation<br/>+13 bullets"]
    B --> C["Final playbook<br/>21 bullets"]
    A -.-> D["8 initial entries retained"]
    D -.-> C
```

## 2. Structure and section comparison

| Section | Initial | Final | Added |
|---|---:|---:|---:|
| Strategies & Hard Rules | 3 | 8 | +5 |
| APIs for Specific Information | 1 | 4 | +3 |
| Code Snippets & Templates | 0 | 0 | 0 |
| Common Mistakes & Correct Strategies | 0 | 0 | 0 |
| Problem-Solving Heuristics | 2 | 2 | 0 |
| Verification Checklist | 0 | 3 | +3 |
| Troubleshooting & Pitfalls | 0 | 2 | +2 |
| Others | 2 | 2 | 0 |
| **Total** | **8** | **21** | **+13** |

```mermaid
xychart-beta
    title "New bullets by playbook section"
    x-axis ["Strategies", "APIs", "Code", "Mistakes", "Heuristics", "Verification", "Troubleshoot", "Others"]
    y-axis "Added bullets" 0 --> 5
    bar [5, 3, 0, 0, 0, 3, 2, 0]
```

**New IDs:** `shr-00009`, `shr-00013`, `shr-00017`, `shr-00018`, `shr-00019`; `api-00010`, `api-00016`, `api-00020`; `vc-00012`, `vc-00015`, `vc-00021`; `ts-00011`, `ts-00014`.

Gaps in numeric IDs do **not** establish deletion without intermediate snapshots or curator operation records.

## 3. Quality-audit methodology

Every newly added bullet was reviewed for: **generalizability** (other AppWorld tasks), **actionability** (specific, usable steps), **redundancy risk** (possible overlap), and **risk if misapplied** (inaccurate or excessively restrictive behavior). Labels of High/Medium/Low are reviewer estimates, **not** helpful/harmful counters or benchmark effects.

### Full 13-bullet audit

| Bullet ID | Section | Theme | Generalizability | Actionability | Redundancy risk | Risk if misapplied | Related bullets | Recommendation | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| `shr-00009` | Strategies | API schema validation | High | High | Medium | High | `shr-00005`; `shr-00018`; `api-00020` | Keep; consolidate | Runtime shape checks useful, but repeated API documentation guidance. |
| `shr-00013` | Strategies | Semi-structured note parsing | Medium | High | Low | Medium | `api-00016`; `vc-00015` | Generalize | Whitespace rule transfers; movie/director example is narrow. |
| `shr-00017` | Strategies | Cache discovered metric keys | Medium–High | Medium | Medium | Medium | `shr-00019`; `vc-00021` | Keep conditionally | Verify schema consistency before caching a key found in a small probe. |
| `shr-00018` | Strategies | Discover available endpoints | High | High | Medium | High | `shr-00009`; `api-00020` | Consolidate | Strong discovery procedure with Spotify-specific examples. |
| `shr-00019` | Strategies | Missing play_count decision | Medium | Medium | Medium | High | `shr-00017`; `vc-00021` | Revise; test | Avoids invented proxies; diagnostic fallback may prematurely end automated tasks. |
| `api-00010` | APIs | Observed Spotify API shapes | Low–Medium | High if verified | Medium | High | `shr-00009`; `api-00020` | Verify against docs | Alternative field names and assumed response shapes may be unreliable. |
| `api-00016` | APIs | Observed note API schema | Low–Medium | Medium | Medium | Medium | `shr-00013`; `vc-00015` | Separate schema/parsing | Useful when verified; tied to notes/movie layout. |
| `api-00020` | APIs | Auth and API-doc checks | High | High | Medium | High | `shr-00005`; `shr-00009`; `shr-00018` | Consolidate | Failed documentation lookup need not imply missing endpoint. |
| `vc-00012` | Verification | Pre-submission Spotify checks | Medium | High | Low | Medium | `misc-00008`; `shr-00009` | Generalize | Useful evidence checks; diagnostic answer may not complete task. |
| `vc-00015` | Verification | Parser diagnostic checklist | Medium–High | High | Medium | Medium | `shr-00013`; `api-00016` | Condense; retain | Good parser test pattern; redact raw content in logs. |
| `vc-00021` | Verification | Metric probing record | Medium–High | Medium | Medium | Medium | `shr-00017`; `shr-00019` | Simplify | Improves traceability; avoid verbose or sensitive logs. |
| `ts-00011` | Troubleshooting | API retry/backoff | High | High | High | Medium | `ts-00014` | Merge | Sleep/jitter may not be available; avoid logging secrets. |
| `ts-00014` | Troubleshooting | Environment-safe retry | High | High | High | High | `ts-00011` | Merge | Bounded retry and structured errors account for sandbox constraints. |

**Important potential issue:** `shr-00019` appropriately prohibits inventing `play_count`, but its suggested “ask user or return diagnostic” outcome could terminate a noninteractive AppWorld task too early. This is an untested concern, not evidence of harm.

**Security observation:** `vc-00015` calls for logging note content, and `ts-00011` for logging endpoint parameters. Future implementations should redact credentials and private data.

## 4. Candidate overlap clusters

| Cluster | New bullet IDs | Relevant older bullet | Why review? |
|---|---|---|---|
| API discovery/schema | `shr-00009`, `shr-00018`, `api-00010`, `api-00020` | `shr-00005` | Some repeated API-doc advice; other parts complementary |
| Notes parsing | `shr-00013`, `api-00016`, `vc-00015` | — | Parsing principle, schema observation and diagnostic checklist overlap |
| Metric discovery | `shr-00017`, `shr-00019`, `vc-00021` | — | Probing, fallback and logging procedures may overlap |
| API retries | `ts-00011`, `ts-00014` | — | Backoff suggestion must respect environment limits |

Possible consolidated retry rule (a **proposal**, not a recorded curator update): “Retry transient API failures a bounded number of times. Use exponential backoff only when the runtime supports it; otherwise use bounded immediate retries. Redact sensitive request fields and report structured failures.”

Do not automatically merge all similar entries: ACE intentionally preserves detailed context, and only held-out testing can establish whether consolidation helps.

## 5. Bullet tracking and logging audit

| Evidence | Status in archived files | Correct interpretation |
|---|---|---|
| Final bullet IDs | **Available: 21/21** | Rule identity exists |
| Initial vs. final net changes | **Available: +13** | Run-level changes, not task-by-task chronology |
| Task-level outcomes | **Available: 3 tasks, 6 passed checks** | Success is observable, not individual-rule effectiveness |
| LLM call cost/usage | **Available: 13 records** | Token and cost metadata only |
| Rule usage references | **Not retained** | **Unknown**, not zero actual uses |
| Per-rule helpful/harmful counters | **Not persisted: 0/21 with fields** | **Unknown**, not zero helpfulness |
| Reflector feedback content | **Not retained in sanitized archive** | Cannot attribute labels to rules |
| Per-task playbook snapshots | **Not archived** | No per-task addition chronology |

```mermaid
flowchart TD
    A["Generator executes task"] --> B["Reflector feedback"]
    B --> C["Curator edits playbook"]
    C --> D["Final playbook: 21 IDs"]
    A --> E["Archived LLM logs: cost/tokens"]
    B -. "Feedback payload redacted" .-> F["Per-bullet labels unavailable"]
    C -. "No per-task snapshots" .-> G["Addition timing unavailable"]
    D --> H["Structure analysis possible"]
    E --> I["Cost analysis possible"]
    F --> J["Causal or usage attribution not possible"]
    G --> J
```

The `logs/<task_id>/lm_calls.sanitized.jsonl` files intentionally omit prompts and responses. The terminal log retains task-completion events only. The team's progress tracker indicates some helpful labels appeared in original execution logs but were not consistently accumulated and saved. Therefore **nothing in the archive supports per-bullet performance attribution**.

### Proposed tracking record (NOT observed output)

```json
{
  "task_id": "82e2fac_1",
  "run_id": "example_run",
  "playbook_version_before": "example_hash_before",
  "playbook_version_after": "example_hash_after",
  "bullet_id": "shr-00009",
  "referenced": true,
  "feedback_label": "helpful",
  "feedback_source": "reflector",
  "feedback_reason": "Validated API response shape",
  "curator_operation": "retain"
}
```

Distinguish **present in playbook**, **referenced by agent**, **labeled helpful/harmful**, and **causally useful**. Counts of feedback labels are not causal effects. Preserve an **unlabeled** count separately.

### Proposed engineering priorities

1. Standardize and persist per-bullet IDs, referenced flags, feedback labels/reasons, source agent, task ID, and playbook version.
2. Aggregate helpful/harmful/**unlabeled** counts with provenance; avoid implying counter values measure causal impact.
3. Save the initial playbook and per-task playbook snapshots for small runs, plus curator operation diffs.
4. Redact tokens, passwords, raw note contents, and identifying task data from any shared diagnostics.
5. Evaluate original vs. consolidated playbook with a controlled held-out ablation before accepting or deleting rules.

## 6. Conclusions for sponsor discussion

**Structure:** ACE-AppWorld preserved eight original instructions and added 13 new entries in four of eight sections.  
**Quality:** New entries are actionable but show four overlap clusters, task-specific details, and some potentially restrictive guidance—hypotheses requiring testing.  
**Observability:** Archived outputs verify task success and growth, but not per-bullet usage, helpful/harmful feedback, or exact creation timing.

**Sponsor questions:** Should we prioritize tracking fields and per-task snapshots before larger depth runs? How should “helpful” and “harmful” be operationally labeled? Should consolidated-playbook testing be its own ablation?

## 7. Limitations and reproducibility

This review relies on committed playbooks, sanitized logs, run summaries, task evaluation reports, and team notes. No additional agent run, semantic similarity model, or held-out ablation was performed. The static audit cannot infer bullet effectiveness, failed attempts, chronology, or the original private reflection content.

**Audit note:** This Markdown report uses GitHub-native Mermaid diagrams, so its figures render directly without a separate image-assets folder.
