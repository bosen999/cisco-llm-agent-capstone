# GPT-5-mini Three-Task Adaptation Dry-Run

Current validated run: `ACE_dryrun_gpt5mini_3tasks_venv1`, executed in the isolated `.venv1` environment on macOS with Python 3.11.15. The user-reported process exit code was 0, with three tasks completed and a final playbook generated. The archived evaluation reports independently show six passed checks and zero failures. This is a training-task smoke test, not a held-out benchmark.

| Task | Passed | Failed | LLM records | Cumulative generator cost file | Sum of logged LLM costs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `82e2fac_1` | 2 | 0 | 3 | 0.01 | 0.02442375 |
| `82e2fac_2` | 2 | 0 | 7 | 0.03 | 0.04328350 |
| `82e2fac_3` | 2 | 0 | 3 | 0.04 | 0.03169500 |

The 13 LLM records total approximately $0.09940225 in logged estimates, not a provider invoice. The `cost.txt` values are rounded cumulative generator costs, not independent per-task totals, and should not be summed. In the current source, `CostTracker.exceeded()` checks only the accumulated generator cost against the overall limit; the per-task limit is stored but not enforced, and reflector/curator costs are not included in that counter. The overall threshold is checked after a generator step, so it is not a hard spending cap. No budget-control code was changed for this validation.

## Evidence

- `tasks/`: evaluation reports and code/data versions. Both answer correctness and no unintended application-data changes passed for all tasks.
- `logs/`: sanitized metadata for all 13 LLM call records and an allowlisted terminal progress summary. Prompts, responses, credentials, and identifiers are omitted.
- `final_playbook.txt`: the new run's learned output; do not use it as the initial input to reproduce this run.
- `environment.snapshot.json`: all 120 installed package versions; dependency compatibility check passed.
- `summary.json`: machine-readable results and cost-source distinctions.
- `evaluation_summary.json`: post-run scoring of this exact `_venv1` experiment's saved outputs, regenerated on 2026-10-28; TGC 100.0%, SGC 100.0%, three training tasks in one scenario. See the [scoring procedure](../../EVALUATION.md). This is not held-out fixed-playbook evaluation.

This directory represents only the current validated baseline. Superseded delivery contents remain available in Git history.

## Optional smoke test

Complete the general [setup](../../ENVIRONMENT_SETUP.md) first. From the execution checkout, set `PROJECT` to the Capstone `ace-appworld/` path and activate `.venv1`:

```bash
cp "$PROJECT/configs/ACE_offline_no_GT_adaptation.jsonnet" experiments/configs/
cp "$PROJECT/configs/ACE_dryrun_gpt5mini_3tasks_venv1.jsonnet" experiments/configs/
cp "$PROJECT/playbooks/appworld_initial_playbook.txt" experiments/playbooks/
export APPWORLD_PROJECT_PATH="$PWD"
```

The exported config resolves identically to the executed config but directly imports the shared base, eliminating the dependency on the superseded dry-run config. It uses three training IDs, one epoch, batch size one, a 12-step limit, and GPT-5-mini for all three roles with caching disabled.

The launcher below explicitly loads local credentials, uses the active Python, and refuses to overwrite existing results. It makes paid model calls:

```bash
python - <<'PYCODE'
import os
import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv

name = "ACE_dryrun_gpt5mini_3tasks_venv1"
log = Path("experiments/dryrun_logs") / f"{name}.log"
output = Path("experiments/outputs") / name
playbook = Path("experiments/playbooks/ace_gpt5mini_dryrun_3tasks_venv1.txt")
for path in (log, output, playbook):
    if path.exists():
        raise SystemExit(f"STOP: already exists: {path}")
load_dotenv(Path(".env"), override=False)
if not os.getenv("OPENAI_API_KEY"):
    raise SystemExit("OPENAI_API_KEY is not loaded.")
os.environ["APPWORLD_PROJECT_PATH"] = str(Path.cwd())
log.parent.mkdir(parents=True, exist_ok=True)
with log.open("x") as file:
    process = subprocess.Popen(
        [sys.executable, "-u", "-m", "appworld.cli", "run", name],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    for line in process.stdout:
        print(line, end="", flush=True)
        file.write(line)
        file.flush()
    code = process.wait()
print("Process exit code:", code)
sys.exit(code)
PYCODE
```

Inspect all three task evaluation reports afterward; process completion alone does not establish task success. For a different research experiment, use the [configuration guide](../../EXPERIMENT_CONFIGURATION.md).
