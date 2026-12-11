"""Generate the Part 1 batch-sweep configs (planner + Zimo's baseline conventions).
Usage: python gen_configs.py [--model openai/gpt-5-mini]
Writes ACE_train30_bs{B}_s{S}.jsonnet and ACE_eval24_bs{B}_s{S}.jsonnet for B in 1,4,8,16 and S in 1,2,3."""
import argparse, pathlib
ap = argparse.ArgumentParser(); ap.add_argument("--model", default="openai/gpt-5-mini"); a = ap.parse_args()
SEEDS = {1: 100, 2: 200, 3: 300}
out = pathlib.Path(__file__).resolve().parents[2] / "configs" / "part1_batch"; out.mkdir(exist_ok=True)

HEAD = '''// {what}
// Fixed settings (ACE Research Planner, Oct 26 2026 + Zimo's Part 1 baseline):
//   GPT-5 mini for all roles, offline, no ground truth, depth 1 (one reflection per task),
//   train_30 (pilot_train, 10 scenarios) -> test_24 (first 24 of test_normal),
//   model seed {seed}, AppWorld random_seed 123, use_cache false, max_steps 40,
//   curator_batch_size default, curator_parallel true, augmented_shuffling_factor 1.
local home = std.extVar("APPWORLD_PROJECT_PATH");
local prompts = home + "/experiments/prompts";
local playbooks = home + "/experiments/playbooks";
local mini = {{
    "name": "{model}",
    "provider": "openai",
    "seed": {seed},
    "retry_after_n_seconds": 10,
    "use_cache": false,
    "max_retries": 5,
}};
'''
for s, seed in SEEDS.items():
    for b in (1, 4, 8, 16):
        # sequential (bs1) writes the path as is; parallel (bs>1) appends _bs{b} itself
        pb = f"train30_s{s}_bs1.txt" if b == 1 else f"train30_s{s}.txt"
        train = HEAD.format(what=f"Part 1 training: depth 1, batch size {b}, seed {s}", model=a.model, seed=seed) + f'''{{
    "type": "ace",
    "config": {{
        "run_type": "ace-adaptation",
        "agent": {{
            "type": "ace_adaptation_react",
            "generator_model_config": mini,
            "reflector_model_config": mini,
            "curator_model_config": mini,
            "appworld_config": {{"random_seed": 123}},
            "logger_config": {{"color": true, "verbose": true}},
            "generator_prompt_file_path": prompts + "/appworld_react_generator_prompt.txt",
            "reflector_prompt_file_path": prompts + "/appworld_react_reflector_no_gt_prompt.txt",
            "curator_prompt_file_path": prompts + "/appworld_react_curator_prompt.txt",
            "initial_playbook_file_path": playbooks + "/appworld_initial_playbook.txt",
            "trained_playbook_file_path": playbooks + "/{pb}",
            "ignore_multiple_calls": true,
            "use_reflector": true,
            "use_gt_code": false,
            "max_steps": 40,
            "max_cost_overall": 30,
            "max_cost_per_task": 2,
            "log_lm_calls": true,
        }},
        "dataset": "train_30",
        "num_epochs": 1,
        "batch_size": {b},
        "augmented_shuffling_factor": 1,
    }}
}}
'''
        trained = f"train30_s{s}_bs{b}.txt"
        ev = HEAD.format(what=f"Part 1 eval: playbook from depth 1, batch size {b}, seed {s}, frozen, on test_24", model=a.model, seed=seed) + f'''{{
    "type": "ace",
    "config": {{
        "run_type": "ace-evaluation",
        "agent": {{
            "type": "ace_evaluation_react",
            "generator_model_config": mini,
            "appworld_config": {{"random_seed": 123}},
            "logger_config": {{"color": true, "verbose": true}},
            "generator_prompt_file_path": prompts + "/appworld_react_generator_prompt.txt",
            "trained_playbook_file_path": playbooks + "/{trained}",
            "ignore_multiple_calls": true,
            "max_steps": 40,
            "max_cost_overall": 30,
            "max_cost_per_task": 2,
            "log_lm_calls": true,
        }},
        "dataset": "test_24",
    }}
}}
'''
        (out / f"ACE_train30_bs{b}_s{s}.jsonnet").write_text(train)
        (out / f"ACE_eval24_bs{b}_s{s}.jsonnet").write_text(ev)
print("wrote", len(list(out.glob("*.jsonnet"))), "configs to", out, "model =", a.model)
