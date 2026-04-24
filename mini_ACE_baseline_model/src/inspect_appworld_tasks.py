from appworld import AppWorld, load_task_ids

def main():
    task_ids = load_task_ids("train")

    print(f"Total train tasks: {len(task_ids)}")
    print("\nFirst 10 task instructions:\n")

    for task_id in task_ids[:10]:
        with AppWorld(task_id=task_id, experiment_name="inspect") as world:
            print("=" * 80)
            print("Task ID:", task_id)
            print("Instruction:")
            print(world.task.instruction)

if __name__ == "__main__":
    main()