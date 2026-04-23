import json
import re
from pathlib import Path
from typing import Any, Dict, List


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK_PATH = PROJECT_ROOT / "playbook" / "ace_playbook.json"
TRAJ_DIR = PROJECT_ROOT / "logs" / "trajectories"
TRAJ_DIR.mkdir(parents=True, exist_ok=True)


def load_playbook() -> Dict[str, Any]:
    with open(PLAYBOOK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_generator_prompt(task: Dict[str, Any], playbook: Dict[str, Any]) -> str:
    return f"""
You are an agent solving tasks.

Current playbook:
Strategies: {playbook.get("strategies", [])}
Rules: {playbook.get("rules", [])}
Pitfalls: {playbook.get("pitfalls", [])}
Templates: {playbook.get("templates", [])}

Task ID: {task["task_id"]}
Task: {task["task_text"]}

Solve the task step by step.
""".strip()


def extract_quoted_text(task_text: str) -> str | None:
    match = re.search(r"'([^']+)'|\"([^\"]+)\"", task_text)
    if not match:
        return None
    return match.group(1) if match.group(1) is not None else match.group(2)


def rule_based_solver(task_text: str, playbook: Dict[str, Any]) -> tuple[str, List[str]]:
    """
    A simple rule-based 'mini agent' that handles a few toy task patterns.
    Returns:
        predicted_answer, steps
    """
    steps: List[str] = []
    text = task_text.strip()
    lowered = text.lower()

    steps.append("Read the task.")
    steps.append("Checked the current playbook for reusable rules.")

    # Rule 1: exact word return
    if "return the exact word" in lowered:
        steps.append("Recognized an exact-word-return pattern.")
        quoted = extract_quoted_text(text)

        if quoted is not None:
            steps.append(f"Extracted target word: {quoted}")
            steps.append("Returned the extracted word directly.")
            return quoted, steps

        # fallback if quotes are not used
        parts = text.split("word", 1)
        if len(parts) > 1:
            candidate = parts[1].strip().strip(".")
            steps.append(f"Used fallback extraction for target word: {candidate}")
            return candidate, steps

    # Rule 2: add two integers
    match_add = re.search(r"add\s+(-?\d+)\s+and\s+(-?\d+)", lowered)
    if match_add:
        a = int(match_add.group(1))
        b = int(match_add.group(2))
        steps.append(f"Recognized an addition task with numbers {a} and {b}.")
        result = str(a + b)
        steps.append(f"Computed result: {result}")
        return result, steps

    # Rule 3: uppercase quoted text
    if "uppercase" in lowered:
        quoted = extract_quoted_text(text)
        steps.append("Recognized an uppercase transformation task.")
        if quoted is not None:
            result = quoted.upper()
            steps.append(f"Transformed '{quoted}' to '{result}'.")
            return result, steps

    # Rule 4: count words
    if "count the number of words in" in lowered:
        quoted = extract_quoted_text(text)
        steps.append("Recognized a word-count task.")
        if quoted is not None:
            count = len(quoted.split())
            steps.append(f"Counted {count} words.")
            return str(count), steps

    # Fallback
    steps.append("No matching rule found.")
    steps.append("Returned a fallback placeholder answer.")
    return "UNKNOWN", steps


def evaluate_answer(predicted_answer: str, expected_answer: str) -> tuple[bool, str]:
    pred = predicted_answer.strip()
    exp = expected_answer.strip()

    if pred == exp:
        return True, "Matched expected answer."

    return False, f"Did not match expected answer. Predicted='{pred}' | Expected='{exp}'"


def run_generator(task: Dict[str, Any]) -> Dict[str, Any]:
    playbook = load_playbook()
    prompt = build_generator_prompt(task, playbook)

    predicted_answer, steps = rule_based_solver(task["task_text"], playbook)
    success, evaluation_feedback = evaluate_answer(
        predicted_answer, task.get("expected_answer", "")
    )

    trajectory = {
        "task_id": task["task_id"],
        "task": task["task_text"],
        "expected_answer": task.get("expected_answer", ""),
        "playbook_used": playbook,
        "generator_prompt": prompt,
        "steps": steps,
        "final_answer": predicted_answer,
        "success": success,
        "evaluation_feedback": evaluation_feedback
    }

    out_path = TRAJ_DIR / f"{task['task_id']}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(trajectory, f, indent=2, ensure_ascii=False)

    return trajectory