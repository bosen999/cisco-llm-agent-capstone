import json
from pathlib import Path

PLAYBOOK_PATH = Path(__file__).resolve().parents[1] / "playbook" / "appworld_playbook.json"

with open(PLAYBOOK_PATH, "r", encoding="utf-8") as f:
    playbook = json.load(f)

print("Loaded AppWorld playbook sections:")
for section, bullets in playbook.items():
    print(f"- {section}: {len(bullets)} bullets")
