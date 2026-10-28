// Yuwei batch pilot: bs=4, 12 pilot_train tasks, GPT-5-mini for all roles, no GT
local base = import "ACE_offline_no_GT_adaptation.jsonnet";
local ids = import "pilot_train12.task_ids.json";
local home = std.extVar("APPWORLD_PROJECT_PATH");
local mini = {
    name: "gpt-5-mini",
    provider: "openai",
    completion_method: "openai",
    max_retries: 3,
    retry_after_n_seconds: 10,
    use_cache: false,
};
{
    type: base.type,
    config: base.config + {
        task_ids: ids,
        batch_size: 4,
        num_epochs: 1,
        agent: base.config.agent + {
            generator_model_config: mini,
            reflector_model_config: mini,
            curator_model_config: mini,
            use_reflector: true,
            use_gt_code: false,
            max_steps: 40,
            max_cost_per_task: 0.5,
            max_cost_overall: 5.0,
            log_lm_calls: true,
            initial_playbook_file_path: home + "/experiments/playbooks/appworld_initial_playbook.txt",
            trained_playbook_file_path: home + "/experiments/playbooks/pilot_trained.txt",  // runner appends _bs4 -> pilot_trained_bs4.txt
        },
    },
}
