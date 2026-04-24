from appworld import AppWorld
from appworld.common.utils import find_all_from_pages, max_by


def get_spotify_main_user(world):
    profile = world.apis.supervisor.show_profile()
    user_email = profile["email"]

    main_users = world.models.admin.MainUser.find_all()
    main_user = next(u for u in main_users if u.email == user_email)

    return main_user


def solve_most_liked_song(world, main_user):
    access_token = world.apis.spotify.access_token_from(main_user)

    playlist_library = find_all_from_pages(
        world.apis.spotify.show_playlist_library,
        access_token=access_token
    )

    library_song_ids = set()

    for playlist in playlist_library:
        library_song_ids |= set(playlist["song_ids"])

    library_songs = [
        world.apis.spotify.show_song(song_id=song_id)
        for song_id in library_song_ids
    ]

    best_song = max_by(library_songs, "like_count")

    return best_song["title"]


def main():
    task_id = "82e2fac_1"

    with AppWorld(
        task_id=task_id,
        experiment_name="baseline_solver",
        add_login_shortcut=True,
        allow_datetime_change=True
    ) as world:

        main_user = get_spotify_main_user(world)

        answer = solve_most_liked_song(world, main_user)
        print("\nPredicted Answer:", answer)

        world.apis.supervisor.complete_task(answer=answer, status="success")

        result = world.evaluate()

        print("\nSuccess:", result.success)
        print("Pass %:", result.pass_percentage)
        print("Failures:", result.failures)


if __name__ == "__main__":
    main()