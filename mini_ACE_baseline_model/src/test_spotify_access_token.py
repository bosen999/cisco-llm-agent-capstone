from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="test_spotify_token",
    add_login_shortcut=True,
    allow_datetime_change=True
) as world:
    User = world.models.spotify.User

    users = User.find_all()
    print(f"Number of Spotify users: {len(users)}")

    for user in users[:5]:
        print("=" * 80)
        print(user)

    user = users[0]
    access_token = world.apis.spotify.access_token_from(user)

    print("\nSelected user:")
    print(user)
    print("\nAccess token:")
    print(access_token)

    playlists = world.apis.spotify.show_playlist_library(
    access_token=access_token,
    page_limit=20
    )

    print("\nPlaylist library:")
    print(playlists)