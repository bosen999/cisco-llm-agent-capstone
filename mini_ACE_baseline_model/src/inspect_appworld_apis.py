from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(task_id=TASK_ID, experiment_name="inspect_spotify") as world:
    print("Task:", world.task.instruction)

    print("\nSpotify API methods/attributes:")
    spotify_attrs = [a for a in dir(world.apis.spotify) if not a.startswith("_")]
    for attr in spotify_attrs:
        print(attr)

    print("\nAPI docs keys:")
    print(type(world.apis.api_docs))
    print(world.apis.api_docs.keys() if hasattr(world.apis.api_docs, "keys") else world.apis.api_docs)