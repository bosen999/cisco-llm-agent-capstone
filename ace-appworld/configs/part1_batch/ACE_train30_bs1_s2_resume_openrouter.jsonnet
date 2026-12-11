// Part 1 training: depth 1, batch size 1, seed 2 -- RESUME from task 18 of train_30.
// The first run stopped at task 18 (6ea6792_3) on an empty OpenRouter response after 17 tasks.
// Sequential (bs=1) training depends only on the current playbook, so this run starts from the
// playbook saved after task 17 and trains on tasks 18-30, writing to the same output playbook.
// Fixed settings (ACE Research Planner, Oct 26 2026 + Zimo's Part 1 baseline):
// GPT-5 mini for all roles, offline, no ground truth, depth 1 (one reflection per task),
// train_30 (pilot_train, 10 scenarios) -> test_24 (first 24 of test_normal),
// model seed 200, AppWorld random_seed 123, use_cache false, max_steps 40,
// curator_batch_size default, curator_parallel true, augmented_shuffling_factor 1.
// Same as Yuwei's configs/part1_batch/*_s2, except the model name: GPT-5 mini is called
// through OpenRouter ("openai/gpt-5-mini"); with an OpenAI key use "gpt-5-mini" instead.
local home = std.extVar("APPWORLD_PROJECT_PATH");
local prompts = home + "/experiments/prompts";
local playbooks = home + "/experiments/playbooks";
local mini = {
    "name": "openai/gpt-5-mini",
    "provider": "openai",
    "seed": 200,
    "retry_after_n_seconds": 10,
    "use_cache": false,
    "max_retries": 5,
};
{
    "type": "ace",
    "config": {
        "run_type": "ace-adaptation",
        "agent": {
            "type": "ace_adaptation_react",
            "generator_model_config": mini,
            "reflector_model_config": mini,
            "curator_model_config": mini,
            "appworld_config": {"random_seed": 123},
            "logger_config": {"color": true, "verbose": true},
            "generator_prompt_file_path": prompts + "/appworld_react_generator_prompt.txt",
            "reflector_prompt_file_path": prompts + "/appworld_react_reflector_no_gt_prompt.txt",
            "curator_prompt_file_path": prompts + "/appworld_react_curator_prompt.txt",
            "initial_playbook_file_path": playbooks + "/train30_s2_bs1_after17.txt",
            "trained_playbook_file_path": playbooks + "/train30_s2_bs1.txt",
            "ignore_multiple_calls": true,
            "use_reflector": true,
            "use_gt_code": false,
            "max_steps": 40,
            "max_cost_overall": 30,
            "max_cost_per_task": 2,
            "log_lm_calls": true,
        },
        "dataset": "train_30_from18",
        "num_epochs": 1,
        "batch_size": 1,
        "augmented_shuffling_factor": 1,
    }
}
