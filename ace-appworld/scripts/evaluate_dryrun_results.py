"""Score saved three-task adaptation outputs; no model calls or playbook updates."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


TASK_IDS = ["82e2fac_1", "82e2fac_2", "82e2fac_3"]
EXPERIMENTS = ["ACE_dryrun_gpt5mini_3tasks", "ACE_dryrun_gpt5mini_3tasks_venv1"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", required=True, choices=EXPERIMENTS)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new output filename.")

    import appworld.evaluator as evaluator
    from appworld.common.path_store import path_store

    for task_id in TASK_IDS:
        dbs = Path(path_store.experiment_outputs) / args.experiment / "tasks" / task_id / "dbs"
        if not dbs.is_dir():
            parser.error(f"Missing saved task databases for {task_id}; run from the execution checkout.")

    # The original evaluate_tasks(save_reports=True) saves individual reports only.
    # Keep existing reports unchanged and explicitly save a numeric-only summary.
    results = evaluator.evaluate_tasks(
        task_ids=TASK_IDS,
        experiment_name=args.experiment,
        save_reports=False,
    )
    summary = {
        "experiment_name": args.experiment,
        "evaluation_kind": "post_run_scoring_of_saved_adaptation_outputs",
        "dataset": "train",
        "task_ids": TASK_IDS,
        "scenario_ids": ["82e2fac"],
        "scope": "Three training tasks in one scenario; not held-out fixed-playbook evaluation.",
        "rescored_at_utc": datetime.now(timezone.utc).isoformat(),
        "evaluator_sha256": hashlib.sha256(Path(evaluator.__file__).read_bytes()).hexdigest(),
        "aggregate": {
            key: results["aggregate"][key]
            for key in ("task_goal_completion", "scenario_goal_completion")
        },
        "individual": {
            task_id: {
                "success": results["individual"][task_id]["success"],
                "passed": len(results["individual"][task_id]["passes"]),
                "failed": len(results["individual"][task_id]["failures"]),
            }
            for task_id in TASK_IDS
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as file:
        json.dump(summary, file, indent=2)
        file.write("\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
