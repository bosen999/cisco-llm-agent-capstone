"""
LLM-based Reflector for AppWorld Tasks
=======================================
This script replaces the rule-based reflector with an LLM call.
The LLM reads the trajectory (steps, success/failure, instruction)
and extracts reusable lessons to update the playbook.

To use:
1. Set your API key:
   export OPENAI_API_KEY="your-key-here"        # for OpenAI
   export ANTHROPIC_API_KEY="your-key-here"     # for Anthropic
2. Set LLM_PROVIDER below to "openai" or "anthropic"
3. Run: python run_appworld_llm_based_reflector.py
"""

import json
import os
from pathlib import Path

# ============================================================
# CONFIG
# ============================================================
LLM_PROVIDER = "openai"    # "openai" or "anthropic"
LLM_MODEL = "gpt-4o-mini"  # or "claude-3-5-haiku-20241022"
TASK_ID = "82e2fac_1"
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TRAJ_DIR = PROJECT_ROOT / "logs" / "trajectories"
REFLECTION_DIR = PROJECT_ROOT / "logs" / "reflections_llm"
PLAYBOOK_PATH = PROJECT_ROOT / "playbook" / "ace_playbook.json"
REFLECTION_DIR.mkdir(parents=True, exist_ok=True)


def load_trajectory(task_id: str) -> dict:
    path = TRAJ_DIR / f"{task_id}.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_playbook() -> dict:
    if PLAYBOOK_PATH.exists():
        with open(PLAYBOOK_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"strategies": [], "rules": [], "pitfalls": [], "templates": []}


def save_playbook(playbook: dict) -> None:
    with open(PLAYBOOK_PATH, "w", encoding="utf-8") as f:
        json.dump(playbook, f, indent=2, ensure_ascii=False)


def build_reflection_prompt(trajectory: dict) -> str:
    steps_str = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(trajectory.get("steps", [])))
    success = trajectory.get("success", False)
    outcome = "SUCCESS" if success else "FAILURE"
    failures = trajectory.get("failures", [])
    failures_str = "\n".join(f"  - {f}" for f in failures) if failures else "  None"

    return f"""You are an expert AI agent coach analyzing a task execution trajectory.
Your job is to extract reusable lessons that will help the agent perform better on future similar tasks.

=== TASK ===
{trajectory.get("instruction", "")}

=== EXECUTION STEPS ===
{steps_str}

=== OUTCOME: {outcome} ===
Predicted answer: {trajectory.get("predicted_answer", "")}
Pass percentage: {trajectory.get("pass_percentage", 0)}%
Failures:
{failures_str}

=== YOUR JOB ===
Based on the trajectory above, extract lessons in these 4 categories:

1. strategies: High-level approaches that worked (or should have been used)
2. rules: Specific rules to always follow for this type of task
3. pitfalls: Mistakes to avoid in the future
4. templates: Step-by-step templates for solving similar tasks

Return ONLY a valid JSON object with these exact keys.
Each value is a list of short, actionable strings (1-2 sentences each).
Do not include any explanation outside the JSON.

Example format:
{{
  "strategies": ["Always retrieve the access token before querying Spotify APIs."],
  "rules": ["Use find_all_from_pages() to handle paginated API results."],
  "pitfalls": ["Do not assume song IDs are unique across playlists without deduplication."],
  "templates": ["1. Get access token -> 2. Load playlist library with pagination -> 3. Collect song IDs -> 4. Fetch song details -> 5. Apply max_by() to find best match."]
}}

Your JSON response:"""


def call_llm(prompt: str) -> str:
    if LLM_PROVIDER == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return response.choices[0].message.content.strip()

    elif LLM_PROVIDER == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        message = client.messages.create(
            model=LLM_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


def parse_llm_reflection(llm_output: str) -> dict:
    """Parse the LLM's JSON response, strip markdown if needed."""
    cleaned = llm_output.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1])
    try:
        parsed = json.loads(cleaned)
        # Ensure all keys exist
        for key in ["strategies", "rules", "pitfalls", "templates"]:
            if key not in parsed:
                parsed[key] = []
        return parsed
    except json.JSONDecodeError as e:
        print(f"Warning: Could not parse LLM output as JSON: {e}")
        print(f"Raw output:\n{llm_output}")
        return {"strategies": [], "rules": [], "pitfalls": [], "templates": []}


def deduplicate(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        cleaned = item.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


def update_playbook(new_reflection: dict) -> dict:
    """Merge new reflection entries into the existing playbook."""
    playbook = load_playbook()
    for key in ["strategies", "rules", "pitfalls", "templates"]:
        playbook[key].extend(new_reflection.get(key, []))
        playbook[key] = deduplicate(playbook[key])
    save_playbook(playbook)
    return playbook


def main():
    print(f"Loading trajectory for task: {TASK_ID}")
    trajectory = load_trajectory(TASK_ID)

    print(f"Task: {trajectory.get('instruction', '')}")
    print(f"Success: {trajectory.get('success', False)}")
    print(f"Pass %: {trajectory.get('pass_percentage', 0)}")

    # Build prompt
    prompt = build_reflection_prompt(trajectory)
    print(f"\n--- Sending to LLM ({LLM_PROVIDER}/{LLM_MODEL}) ---")

    # Call LLM
    llm_output = call_llm(prompt)
    print(f"\n--- LLM Raw Output ---\n{llm_output}\n")

    # Parse reflection
    reflection = parse_llm_reflection(llm_output)
    print("--- Parsed Reflection ---")
    for key, items in reflection.items():
        print(f"  {key}:")
        for item in items:
            print(f"    - {item}")

    # Update playbook
    updated_playbook = update_playbook(reflection)
    print(f"\n--- Updated Playbook Sizes ---")
    for key, items in updated_playbook.items():
        print(f"  {key}: {len(items)} entries")

    # Save reflection log
    reflection_log = {
        "task_id": TASK_ID,
        "llm_provider": LLM_PROVIDER,
        "llm_model": LLM_MODEL,
        "trajectory_success": trajectory.get("success", False),
        "reflection": reflection,
        "prompt": prompt,
        "llm_raw_output": llm_output,
    }
    out_path = REFLECTION_DIR / f"{TASK_ID}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(reflection_log, f, indent=2, ensure_ascii=False)
    print(f"\nSaved reflection log to: {out_path}")
    print("Playbook updated successfully!")


if __name__ == "__main__":
    main()
