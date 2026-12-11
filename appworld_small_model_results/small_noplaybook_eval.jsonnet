// Part 3 step 1: small open-source model, NO playbook, eval only.
// Put this file in experiments/configs/  and  empty_playbook.txt in experiments/playbooks/
// Run:      appworld run small_noplaybook_eval
// Score:    appworld evaluate small_noplaybook_eval test_24
local project_home_path = std.extVar("APPWORLD_PROJECT_PATH");
local experiment_prompts_path = project_home_path + "/experiments/prompts";
local experiment_playbooks_path = project_home_path + "/experiments/playbooks";

// ======= the only lines you normally change =======
local SMALL_MODEL = "qwen/qwen3-30b-a3b-instruct-2507";  // OpenRouter model ID (backup: "openai/gpt-oss-20b")
local PROVIDER = "openai";   // OpenRouter is OpenAI-compatible: set OPENAI_BASE_URL + OPENAI_API_KEY in the terminal
local DATASET = "test_24";                                // test_smoke (3 tasks) first, then test_24
local PLAYBOOK = "empty_playbook.txt";                    // or appworld_initial_playbook.txt for the starter-playbook run
// ==================================================

local generator_model_config = {
    "name": SMALL_MODEL,
    "provider": PROVIDER,
    "temperature": 0,
    "seed": 100,
    "stop": ["<|endoftext|>", "<|eot_id|>", "<|start_header_id|>"],
    "logprobs": false,
    "top_logprobs": null,
    "frequency_penalty": 0,
    "presence_penalty": 0,
    "n": 1,
    "response_format": {"type": "text"},
    "retry_after_n_seconds": 10,
    "use_cache": true,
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
            "max_cost_overall": 20,
            "max_cost_per_task": 1,
            "log_lm_calls": true,
        },
        "dataset": DATASET,
    }
}
