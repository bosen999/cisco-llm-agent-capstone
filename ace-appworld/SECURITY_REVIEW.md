# Security Review and Sharing Policy

Review date: October 27, 2026. Scope: the ACE-AppWorld delivery files, not the entire repository or its history.

## Checks performed

- Exact matching against the locally available API key found no matches; the key was not printed or saved in the package.
- Pattern checks for common provider, GitHub and AWS keys, JWTs, private keys, credential-bearing URLs, and long credential assignments found no matches.
- LLM exports use an allowlist: call sequence, fixed model/provider, numeric token usage, and cost. Prompts, responses, credentials, and request identifiers are omitted.
- The terminal export records source size and line count and allows only complete numeric test-count lines. No lines matched, so its event list is empty; it is not an execution transcript.
- Playbooks, configuration, patches, and evaluation reports were reviewed. Password/token references in playbooks are field names or placeholders, not actual credentials.
- No `.env`, virtual environment, upstream dataset, task database, or raw transcript is included.
- Configuration parsing and model/task selections were checked. Both patches apply sequentially to the pinned base; patched Python files passed syntax checks. No paid experiment was rerun.

The directory reorganization preserves configuration, patch, playbook, and result bytes; documentation and the checksum manifest are updated for the new layout. Before the update is pushed, the staged file list, file contents, hashes, and whitespace are checked again.

## Future deliveries

Use explicit paths when staging changes, then review the staged diff before pushing a feature branch. Never stage unrelated local changes such as the existing tracked `.DS_Store` modification. Ignore rules do not untrack files already in Git.

Re-sanitize new logs before adding them to `results/`. Pattern matching cannot guarantee detection of every unknown secret, and the checksum manifest is an integrity aid, not a security scanner.
