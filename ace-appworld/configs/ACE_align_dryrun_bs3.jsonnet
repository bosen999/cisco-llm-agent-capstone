// Ginger's dry run settings, only batch_size changed to 3. Original header:
// Re-run of Ginger's dry run (ACE_dryrun_gpt5mini_3tasks_venv1) with identical settings,
// on Yuwei's environment, to check that the two setups give matching results.
local base = import "ACE_offline_no_GT_adaptation.jsonnet";
local mini = {
    name: "gpt-5-mini",
    provider: "openai",
    completion_method: "openai",
    max_retries: 1,
    retry_after_n_seconds: null,
    use_cache: false,
};
{
    type: base.type,
    config: base.config + {
        task_ids: [
            "82e2fac_1",
            "82e2fac_2",
            "82e2fac_3",
        ],
        batch_size: 3,
        num_epochs: 1,
        agent: base.config.agent + {
            generator_model_config: mini,
            reflector_model_config: mini,
            curator_model_config: mini,
            use_reflector: true,
            use_gt_code: false,
            max_steps: 12,
            max_cost_per_task: 0.25,
            max_cost_overall: 1.0,
            log_lm_calls: true,
            trained_playbook_file_path:
                std.extVar("APPWORLD_PROJECT_PATH") +
                "/experiments/playbooks/align_dryrun.txt",  // runner appends _bs3
        },
    },
}
