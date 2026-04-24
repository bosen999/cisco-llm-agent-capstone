from appworld import AppWorld

TASK_ID = "82e2fac_1"

METHODS = [
    "show_playlist_library",
    "show_playlist",
    "show_song_library",
    "show_album_library",
    "show_album",
    "show_song",
    "show_song_review",
    "review_song",
    "update_song_review",
]

with AppWorld(task_id=TASK_ID, experiment_name="inspect_spotify_docs") as world:
    for method in METHODS:
        print("=" * 100)
        print(method)
        print(world.apis.api_docs.show_api_doc(app_name="spotify", api_name=method))