"""
LLM-based Generator for AppWorld Tasks
=======================================
This script replaces the rule-based solver with an LLM API call.
The LLM receives the current playbook + task, and reasons to produce an answer.

To use:
1. Set your API key in the environment variable:
   export OPENAI_API_KEY="your-key-here"        # for OpenAI
   export ANTHROPIC_API_KEY="your-key-here"     # for Anthropic
2. Set LLM_PROVIDER below to "openai" or "anthropic"
3. Run: python run_appworld_llm_based_generator.py
"""

from appworld import AppWorld
from appworld.common.utils import find_all_from_pages, max_by
import json
import os
from pathlib import Path

# ============================================================
# CONFIG — change these to match your API
# ============================================================
LLM_PROVIDER = "openai"   # "openai" or "anthropic"
LLM_MODEL = "gpt-4o-mini" # or "claude-3-5-haiku-20241022" for Anthropic
TASK_ID = "82e2fac_1"
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs" / "trajectories_llm"
PLAYBOOK_PATH = PROJECT_ROOT / "playbook" / "ace_playbook.json"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def load_playbook() -> dict:
    if PLAYBOOK_PATH.exists():
        with open(PLAYBOOK_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"strategies": [], "rules": [], "pitfalls": [], "templates": []}


def format_playbook(playbook: dict) -> str:
    """Convert playbook dict into a readable string for the prompt."""
    lines = []
    if playbook.get("strategies"):
        lines.append("STRATEGIES:")
        for s in playbook["strategies"]:
            lines.append(f"  - {s}")
    if playbook.get("rules"):
        lines.append("RULES:")
        for r in playbook["rules"]:
            lines.append(f"  - {r}")
    if playbook.get("pitfalls"):
        lines.append("PITFALLS TO AVOID:")
        for p in playbook["pitfalls"]:
            lines.append(f"  - {p}")
    if playbook.get("templates"):
        lines.append("TEMPLATES:")
        for t in playbook["templates"]:
            lines.append(f"  - {t}")
    return "\n".join(lines) if lines else "No playbook entries yet."


def build_prompt(task_instruction: str, playbook: dict) -> str:
    playbook_str = format_playbook(playbook)
    return f"""You are an intelligent agent solving AppWorld tasks.
You have access to a playbook of strategies learned from previous tasks.

=== PLAYBOOK ===
{playbook_str}

=== TASK ===
{task_instruction}

=== INSTRUCTIONS ===
- Read the task carefully.
- Use relevant strategies from the playbook if applicable.
- Think step by step.
- Return ONLY the final answer as a plain string, nothing else.
- Do not explain your reasoning in the final answer.

Final answer:"""


def call_llm(prompt: str) -> str:
    """Call the LLM API and return the response text."""

    if LLM_PROVIDER == "openai":
        # pip install openai
        from openai import OpenAI
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return response.choices[0].message.content.strip()

    elif LLM_PROVIDER == "anthropic":
        # pip install anthropic
        import anthropic
        client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        message = client.messages.create(
            model=LLM_MODEL,
            max_tokens=256,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}. Use 'openai' or 'anthropic'.")


def main():
    steps = []
    playbook = load_playbook()

    with AppWorld(
        task_id=TASK_ID,
        experiment_name="llm_based_generator",
        add_login_shortcut=True,
        allow_datetime_change=True,
    ) as world:

        steps.append("Loaded AppWorld task")
        task_instruction = world.task.instruction
        print(f"Task: {task_instruction}")

        # Build prompt with playbook
        prompt = build_prompt(task_instruction, playbook)
        steps.append("Built prompt with playbook")
        print(f"\n--- Prompt sent to LLM ---\n{prompt}\n--------------------------\n")

        # Call LLM
        answer = call_llm(prompt)
        steps.append(f"LLM returned answer: {answer}")
        print(f"LLM Answer: {answer}")

        # Submit answer to AppWorld
        steps.append("Submitted answer to supervisor")
        world.apis.supervisor.complete_task(answer=answer, status="success")

        # Evaluate
        result = world.evaluate()
        steps.append("Evaluated task result")

        print(f"\nSuccess: {result.success}")
        print(f"Pass %: {result.pass_percentage}")

        # Save trajectory
        trajectory = {
            "task_id": TASK_ID,
            "instruction": task_instruction,
            "category": "spotify",
            "llm_provider": LLM_PROVIDER,
            "llm_model": LLM_MODEL,
            "playbook_used": playbook,
            "prompt": prompt,
            "predicted_answer": answer,
            "success": result.success,
            "pass_percentage": result.pass_percentage,
            "failures": result.failures,
            "steps": steps,
        }

        out_path = LOG_DIR / f"{TASK_ID}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(trajectory, f, indent=2, ensure_ascii=False)

        print(f"\nSaved trajectory to: {out_path}")


if __name__ == "__main__":
    main()
