import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

TRAJ_PATH = PROJECT_ROOT / "logs" / "trajectories" / "82e2fac_1.json"
PLAYBOOK_PATH = PROJECT_ROOT / "playbook" / "appworld_playbook.json"
REFLECTION_DIR = PROJECT_ROOT / "logs" / "reflections"
REFLECTION_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def deduplicate(items):
    seen = set()
    output = []
    for item in items:
        key = item.strip().lower()
        if key not in seen:
            seen.add(key)
            output.append(item)
    return output


def reflect(trajectory):
    steps = trajectory.get("steps", [])
    category = trajectory.get("category", "unknown")
    success = trajectory.get("success", False)
    failures = trajectory.get("failures", [])

    reflection = {
        "task_id": trajectory["task_id"],
        "category": category,
        "success": success,
        "strategies_and_hard_rules": [],
        "useful_code_snippets": [],
        "troubleshooting_and_pitfalls": [],
        "summary": ""
    }

    if any("active task user" in s.lower() for s in steps):
        reflection["strategies_and_hard_rules"].append(
            "Use the active task user from the supervisor profile rather than assuming the first user."
        )

    if any("pagination" in s.lower() for s in steps):
        reflection["strategies_and_hard_rules"].append(
            "Use pagination helpers to retrieve all available records before making a decision."
        )
        reflection["troubleshooting_and_pitfalls"].append(
            "Do not assume the first page of API results contains all relevant records."
        )

    if category == "spotify":
        reflection["strategies_and_hard_rules"].append(
            "For Spotify tasks, aggregate data across all relevant playlists before selecting a final result."
        )
        reflection["useful_code_snippets"].append(
            "playlist_library = find_all_from_pages(world.apis.spotify.show_playlist_library, access_token=access_token)"
        )

    if any("submitted answer" in s.lower() for s in steps):
        reflection["strategies_and_hard_rules"].append(
            "Submit the final answer through the supervisor API before calling world.evaluate()."
        )

    if success:
        reflection["summary"] = (
            "Successful trajectory. The execution pattern can be reused for similar AppWorld tasks."
        )
    else:
        reflection["troubleshooting_and_pitfalls"].append(
            f"Task failed with errors: {failures}"
        )
        reflection["summary"] = (
            "Failed trajectory. The failure should be used to create corrective playbook rules."
        )

    return reflection


def curate(playbook, reflection):
    for section in [
        "strategies_and_hard_rules",
        "useful_code_snippets",
        "troubleshooting_and_pitfalls"
    ]:
        old_items = playbook.get(section, [])
        new_items = reflection.get(section, [])
        playbook[section] = deduplicate(old_items + new_items)

    return playbook


def main():
    trajectory = load_json(TRAJ_PATH)
    playbook = load_json(PLAYBOOK_PATH)

    reflection = reflect(trajectory)
    updated_playbook = curate(playbook, reflection)

    reflection_path = REFLECTION_DIR / f"{trajectory['task_id']}.json"

    save_json(reflection_path, reflection)
    save_json(PLAYBOOK_PATH, updated_playbook)

    print("Reflection saved to:", reflection_path)
    print("Playbook updated:", PLAYBOOK_PATH)
    print("\nReflection summary:")
    print(reflection["summary"])


if __name__ == "__main__":
    main()
