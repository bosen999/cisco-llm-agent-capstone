from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(task_id=TASK_ID, experiment_name="inspect_login") as world:
    print("Task instruction:")
    print(world.task.instruction)

    print("\nTask attributes:")
    for attr in dir(world.task):
        if not attr.startswith("_"):
            print(attr)

    print("\nWorld requester:")
    print(world.requester)

    print("\nRequester attributes:")
    for attr in dir(world.requester):
        if not attr.startswith("_"):
            print(attr)