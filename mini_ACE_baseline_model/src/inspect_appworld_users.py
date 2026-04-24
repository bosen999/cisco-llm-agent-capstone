from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="inspect_spotify_models",
    add_login_shortcut=True
) as world:
    print("Spotify model attributes:")
    for attr in dir(world.models.spotify):
        if not attr.startswith("_"):
            print(attr)