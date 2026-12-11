// Part 1 eval: playbook from depth 1, batch size 16, seed 1, frozen, on test_24
// Fixed settings (ACE Research Planner, Oct 26 2026 + Zimo's Part 1 baseline):
//   GPT-5 mini for all roles, offline, no ground truth, depth 1 (one reflection per task),
//   train_30 (pilot_train, 10 scenarios) -> test_24 (first 24 of test_normal),
//   model seed 100, AppWorld random_seed 123, use_cache false, max_steps 40,
//   curator_batch_size default, curator_parallel true, augmented_shuffling_factor 1.
local home = std.extVar("APPWORLD_PROJECT_PATH");
local prompts = home + "/experiments/prompts";
local playbooks = home + "/experiments/playbooks";
local mini = {
    "name": "gpt-5-mini",
    "provider": "openai",
    "seed": 100,
    "retry_after_n_seconds": 10,
    "use_cache": false,
    "max_retries": 5,
};
{
    "type": "ace",
    "config": {
        "run_type": "ace-evaluation",
        "agent": {
            "type": "ace_evaluation_react",
            "generator_model_config": mini,
            "appworld_config": {"random_seed": 123},
            "logger_config": {"color": true, "verbose": true},
            "generator_prompt_file_path": prompts + "/appworld_react_generator_prompt.txt",
            "trained_playbook_file_path": playbooks + "/train30_s1_bs16.txt",
            "ignore_multiple_calls": true,
            "max_steps": 40,
            "max_cost_overall": 30,
            "max_cost_per_task": 2,
            "log_lm_calls": true,
        },
        "dataset": "test_24",
    }
}
