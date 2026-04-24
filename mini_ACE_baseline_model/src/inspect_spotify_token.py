from appworld import AppWorld
import inspect

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="inspect_token",
    add_login_shortcut=True
) as world:
    print(world.apis.spotify.access_token_from)
    print(inspect.signature(world.apis.spotify.access_token_from))
    print(inspect.getsource(world.apis.spotify.access_token_from))