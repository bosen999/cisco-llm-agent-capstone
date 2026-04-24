import json
from pathlib import Path
from typing import Any, Dict, List


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFLECTION_DIR = PROJECT_ROOT / "logs" / "reflections"
REFLECTION_DIR.mkdir(parents=True, exist_ok=True)


def detect_task_type(task_text: str) -> str:
    text = task_text.lower()

    if "return the exact word" in text:
        return "exact_word_extraction"
    if "add" in text and "and" in text:
        return "arithmetic_addition"
    if "uppercase" in text:
        return "text_transformation"
    if "count the number of words" in text:
        return "word_counting"

    return "unknown"


def summarize_steps(steps: List[str]) -> str:
    return " | ".join(steps)


def run_reflector(trajectory: Dict[str, Any]) -> Dict[str, Any]:
    task_id = trajectory["task_id"]
    task_text = trajectory["task"]
    success = trajectory["success"]
    feedback = trajectory["evaluation_feedback"]
    steps = trajectory.get("steps", [])
    task_type = detect_task_type(task_text)

    strategies = []
    rules = []
    pitfalls = []
    templates = []

    if task_type == "exact_word_extraction":
        strategies.append(
            "For exact-word tasks, extract the target word directly from quotes when available."
        )
        rules.append(
            "Do not add extra explanation when the task asks for an exact word."
        )
        templates.append(
            "Exact word template: identify quoted target -> return only the target string."
        )

    elif task_type == "arithmetic_addition":
        strategies.append(
            "For arithmetic tasks, identify the operation and numbers before computing."
        )
        rules.append(
            "Return numeric answers as plain strings unless the task requests explanation."
        )
        templates.append(
            "Addition template: parse two integers -> compute sum -> verify result."
        )

    elif task_type == "text_transformation":
        strategies.append(
            "For text transformation tasks, preserve the original content while applying only the requested transformation."
        )
        rules.append(
            "When converting to uppercase, return only the transformed text."
        )
        templates.append(
            "Uppercase template: extract quoted text -> apply .upper() -> return result."
        )

    elif task_type == "word_counting":
        strategies.append(
            "For word-count tasks, extract the target phrase first, then count whitespace-separated tokens."
        )
        rules.append(
            "Return only the count when the task asks for the number of words."
        )
        templates.append(
            "Word count template: extract quoted phrase -> split by spaces -> return count."
        )

    else:
        strategies.append(
            "For unfamiliar tasks, first classify the task type before attempting to answer."
        )
        rules.append(
            "If no known pattern applies, avoid guessing and mark the task as needing review."
        )
        pitfalls.append(
            "Unknown task types are likely to fail if handled with generic fallback logic."
        )

    if success:
        strategies.append(
            f"The approach used for task type '{task_type}' succeeded and can be reused for similar tasks."
        )
    else:
        pitfalls.append(
            f"The attempt failed for task type '{task_type}'. Review extraction, formatting, or verification logic."
        )
        rules.append(
            "Always compare the predicted answer against the expected output format before finalizing."
        )

    reflection = {
        "task_id": task_id,
        "task_type": task_type,
        "success": success,
        "strategies": strategies,
        "rules": rules,
        "pitfalls": pitfalls,
        "templates": templates,
        "summary": {
            "task": task_text,
            "steps_observed": summarize_steps(steps),
            "feedback": feedback,
            "lesson": (
                "Successful trajectory produced reusable strategy."
                if success
                else "Failed trajectory produced corrective lesson."
            )
        }
    }

    out_path = REFLECTION_DIR / f"{task_id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(reflection, f, indent=2, ensure_ascii=False)

    return reflection
