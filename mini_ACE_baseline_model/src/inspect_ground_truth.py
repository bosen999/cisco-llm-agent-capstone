from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="inspect_gt",
    add_login_shortcut=True,
    allow_datetime_change=True
) as world:
    gt = world.task.ground_truth

    print("Ground truth attributes:")
    for attr in dir(gt):
        if not attr.startswith("_"):
            try:
                print(attr, getattr(gt, attr))
            except Exception as e:
                print(attr, "ERROR:", e)

    print("\nGround truth dict if available:")
    if hasattr(gt, "to_dict"):
        print(gt.to_dict())