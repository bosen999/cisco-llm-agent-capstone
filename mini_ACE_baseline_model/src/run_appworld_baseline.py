from appworld import AppWorld
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SUBSET_PATH = PROJECT_ROOT / "data" / "appworld_task_subset.json"
OUT_PATH = PROJECT_ROOT / "results" / "appworld_inspection.json"

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_subset():
    with open(SUBSET_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    tasks = load_subset()
    results = []

    for task in tasks:
        task_id = task["task_id"]

        with AppWorld(task_id=task_id, experiment_name="mini_ace_appworld") as world:
            results.append({
                "task_id": task_id,
                "instruction": world.task.instruction,
                "available_apps": list(world.apis.keys()) if hasattr(world, "apis") else "check_needed"
            })

            print("=" * 80)
            print("Task ID:", task_id)
            print("Instruction:", world.task.instruction)
            print("World loaded successfully.")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nSaved inspection results to {OUT_PATH}")


if __name__ == "__main__":
    main()