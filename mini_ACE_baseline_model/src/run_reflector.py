import json
from pathlib import Path
from typing import Any, Dict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFLECTION_DIR = PROJECT_ROOT / "logs" / "reflections"
REFLECTION_DIR.mkdir(parents=True, exist_ok=True)


def run_reflector(trajectory: Dict[str, Any]) -> Dict[str, Any]:
    success = trajectory["success"]
    task_text = trajectory["task"]
    feedback = trajectory["evaluation_feedback"]

    if success:
        reflection = {
            "task_id": trajectory["task_id"],
            "strategies": [
                f"For tasks like '{task_text}', keep using a structured step-by-step approach."
            ],
            "rules": [
                "Validate the final answer before returning it."
            ],
            "pitfalls": [],
            "templates": [
                "Use a simple plan: understand task -> solve -> verify."
            ],
            "summary": f"Task succeeded. Feedback: {feedback}"
        }
    else:
        reflection = {
            "task_id": trajectory["task_id"],
            "strategies": [
                f"For tasks like '{task_text}', break the problem into smaller checks before finalizing the answer."
            ],
            "rules": [
                "Always compare the generated answer against the expected format or target if available."
            ],
            "pitfalls": [
                "Do not return the first answer without verification."
            ],
            "templates": [
                "Use a plan: parse task -> reason step by step -> verify output."
            ],
            "summary": f"Task failed. Feedback: {feedback}"
        }

    out_path = REFLECTION_DIR / f"{trajectory['task_id']}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(reflection, f, indent=2, ensure_ascii=False)

    return reflection