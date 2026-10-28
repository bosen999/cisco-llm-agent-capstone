# Security Review and Sharing Policy

Scope: the current ACE-AppWorld delivery, not unrelated repository files or Git history.

- The current results come from `ACE_dryrun_gpt5mini_3tasks_venv1`. Three reports each show two passed tests and zero failed tests. The isolated environment's 120 packages passed `uv pip check`.
- The exported config was resolved and compared with the executed config; the results are identical. Two verified source patches are retained unchanged.
- LLM exports retain only sequence, fixed model/provider, numeric token usage, and cost. All prompts, responses, credentials, and request identifiers are omitted. Terminal exports retain only exact task-completion counters and source size/line count.
- The final playbook, configuration, reports, version constraints, and documentation are scanned for available local secret values and common credential patterns before staging. No secrets are printed or saved as part of this check.
- Environment metadata contains package names/versions and platform information, not environment variables or private package-index URLs.
- No `.env`, virtual environment, downloaded upstream dataset, task database, or raw transcript is included. Raw local experiment files are preserved outside this delivery.
- The manifest and staged content are checked before push. The existing tracked `.DS_Store` modification is excluded.

The new run replaces the previous delivery at the same result location; Git history preserves the prior version. This packaging update does not rerun model calls or modify either local environment. New raw logs must be sanitized before sharing. Pattern scans cannot detect every possible unknown secret; the manifest is an integrity aid, not a security scanner.
