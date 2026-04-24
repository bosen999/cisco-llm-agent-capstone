from appworld import AppWorld
from appworld.common.utils import find_all_from_pages, max_by
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs" / "trajectories"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_spotify_main_user(world):
    profile = world.apis.supervisor.show_profile()
    user_email = profile["email"]

    main_users = world.models.admin.MainUser.find_all()
    main_user = next(u for u in main_users if u.email == user_email)

    return main_user


def solve_most_liked_song(world, main_user, steps):
    steps.append("Retrieved Spotify access token")
    access_token = world.apis.spotify.access_token_from(main_user)

    steps.append("Loaded playlist library with pagination")
    playlist_library = find_all_from_pages(
        world.apis.spotify.show_playlist_library,
        access_token=access_token
    )

    library_song_ids = set()

    steps.append("Collected song IDs from playlists")
    for playlist in playlist_library:
        library_song_ids |= set(playlist["song_ids"])

    steps.append("Fetched song details")
    library_songs = [
        world.apis.spotify.show_song(song_id=song_id)
        for song_id in library_song_ids
    ]

    steps.append("Selected most liked song")
    best_song = max_by(library_songs, "like_count")

    return best_song["title"]


def main():
    task_id = "82e2fac_1"
    steps = []

    with AppWorld(
        task_id=task_id,
        experiment_name="appworld_with_logging",
        add_login_shortcut=True,
        allow_datetime_change=True
    ) as world:

        steps.append("Loaded AppWorld task")

        main_user = get_spotify_main_user(world)
        steps.append("Retrieved active task user")

        answer = solve_most_liked_song(world, main_user, steps)

        steps.append("Submitted answer to supervisor")
        world.apis.supervisor.complete_task(answer=answer, status="success")

        result = world.evaluate()

        steps.append("Evaluated task result")

        # ===== save trajectory =====
        trajectory = {
            "task_id": task_id,
            "instruction": world.task.instruction,
            "category": "spotify",
            "predicted_answer": answer,
            "success": result.success,
            "pass_percentage": result.pass_percentage,
            "failures": result.failures,
            "steps": steps
        }

        out_path = LOG_DIR / f"{task_id}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(trajectory, f, indent=2, ensure_ascii=False)

        print("\nSaved trajectory to:", out_path)
        print("Success:", result.success)
        print("Pass %:", result.pass_percentage)


if __name__ == "__main__":
    main()
