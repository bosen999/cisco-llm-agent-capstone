// Part 1 row 0: GPT-5 mini + STARTER playbook, eval only, seed 3 of 3, on test_24.
// Run:    python -m appworld.cli run gpt5mini_starter_s3
// Score:  python -m appworld.cli evaluate gpt5mini_starter_s3 test_24
// Uses OpenRouter like the Qwen run (OPENAI_BASE_URL + OPENAI_API_KEY in the terminal).
local project_home_path = std.extVar("APPWORLD_PROJECT_PATH");
local experiment_prompts_path = project_home_path + "/experiments/prompts";
local experiment_playbooks_path = project_home_path + "/experiments/playbooks";

// ======= the only lines you normally change =======
local MODEL = "openai/gpt-5-mini";       // OpenRouter model ID
local DATASET = "test_24";            // test_smoke (3 tasks) first, then test_24
local PLAYBOOK = "appworld_initial_playbook.txt";
// ==================================================

// GPT-5 mini is a reasoning model: it only accepts the default temperature and rejects
// stop / logprobs / penalty parameters, so those are left out here on purpose.
local generator_model_config = {
    "name": MODEL,
    "provider": "openai",
    "seed": 300,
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
            "generator_model_config": generator_model_config,
            "appworld_config": {"random_seed": 123},
            "logger_config": {"color": true, "verbose": true},
            "generator_prompt_file_path": experiment_prompts_path + "/appworld_react_generator_prompt.txt",
            "trained_playbook_file_path": experiment_playbooks_path + "/" + PLAYBOOK,
            "ignore_multiple_calls": true,
            "max_steps": 40,
            "max_cost_overall": 30,
            "max_cost_per_task": 2,
            "log_lm_calls": true,
        },
        "dataset": DATASET,
    }
}
