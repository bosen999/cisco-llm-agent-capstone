import json
from pathlib import Path
from typing import Any, Dict, List

from run_generator import run_generator
from run_reflector import run_reflector


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK_PATH = PROJECT_ROOT / "playbook" / "ace_playbook.json"
RESULTS_PATH = PROJECT_ROOT / "results" / "summary.json"
DATA_PATH = PROJECT_ROOT / "data" / "task_subset.json"


def load_playbook() -> Dict[str, List[str]]:
    with open(PLAYBOOK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_playbook(playbook: Dict[str, List[str]]) -> None:
    with open(PLAYBOOK_PATH, "w", encoding="utf-8") as f:
        json.dump(playbook, f, indent=2, ensure_ascii=False)


def deduplicate_keep_order(items: List[str]) -> List[str]:
    seen = set()
    result = []
    for item in items:
        cleaned = item.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result

def should_keep_bullet(text: str) -> bool:
    bad_phrases = [
        "For tasks like",
        "The approach used for task type",
        "keep using a structured step-by-step approach",
        "break the problem into smaller checks"
    ]

    return not any(phrase in text for phrase in bad_phrases)


def normalize_bullet(text: str) -> str:
    return text.strip().replace("  ", " ")


def update_playbook(reflection: Dict[str, Any]) -> Dict[str, List[str]]:
    playbook = load_playbook()

    for key in ["strategies", "rules", "pitfalls", "templates"]:
        new_items = reflection.get(key, [])
        cleaned_items = [
            normalize_bullet(item)
            for item in new_items
            if should_keep_bullet(item)
        ]

        playbook[key].extend(cleaned_items)
        playbook[key] = deduplicate_keep_order(playbook[key])

    save_playbook(playbook)
    return playbook


def load_tasks() -> List[Dict[str, Any]]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    tasks = load_tasks()
    results = []

    for task in tasks:
        trajectory = run_generator(task)
        reflection = run_reflector(trajectory)
        updated_playbook = update_playbook(reflection)

        results.append({
            "task_id": task["task_id"],
            "success": trajectory["success"],
            "final_answer": trajectory["final_answer"],
            "evaluation_feedback": trajectory["evaluation_feedback"],
            "reflection_summary": reflection["summary"],
            "playbook_sizes": {
                "strategies": len(updated_playbook["strategies"]),
                "rules": len(updated_playbook["rules"]),
                "pitfalls": len(updated_playbook["pitfalls"]),
                "templates": len(updated_playbook["templates"]),
            }
        })

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("Pipeline finished.")
    print(f"Processed {len(results)} tasks.")
    print(f"Results saved to: {RESULTS_PATH}")


if __name__ == "__main__":
    main()