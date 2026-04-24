# AppWorld Baseline Guideline

## Goal
This folder contains a small AppWorld baseline for testing an ACE-style workflow.

## Current Milestone
We successfully solved the first real AppWorld task:

- Task ID: `82e2fac_1`
- Result: Success = True, Pass = 100%

## Key Lessons

### 1. Use the correct task user
Do not use `User.find_all()[0]` directly.

Instead, get the active task user through the supervisor profile.

### 2. Use AppWorld login shortcut
Create the world with `add_login_shortcut=True` and `allow_datetime_change=True`.

### 3. Use pagination
Do not only read the first page of API results. Use `find_all_from_pages`.

### 4. AppWorld API responses are dictionaries
Use dictionary access like `playlist["song_ids"]`, not object access like `playlist.song_ids`.

### 5. Evaluate through supervisor
Submit the answer with `world.apis.supervisor.complete_task(...)`, then call `world.evaluate()`.


So far, we have manually performed reflection while debugging the AppWorld generator. The next step is to formalize that process by logging AppWorld trajectories, passing them to a reflector, and curating reusable lessons into the playbook.
