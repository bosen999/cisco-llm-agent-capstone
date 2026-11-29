#!/usr/bin/env python3
"""Per-experiment settings for the playbook ablation, derived from one prepared experiment directory.

Every Part B script (run_calibration, prepare_targeted_dedup, launch_eval, summarize) takes the
experiment directory written by prepare_variants.py (e.g. results/playbook_ablation/r3_bs20) and reads
everything playbook-specific from it, so nothing has to be edited per playbook:

  experiment       run-name identifier (pbabl_<experiment>_<condition>), from run_manifest.json
  source_sha256    hash of original.txt; must equal run_manifest.json and every original_s* playbook
  original_rules   rule count of original.txt
  drop10, drop60   random_drop_10 / random_drop_60 deletion counts, from the manifest and checked
                   against each random_drop_* transformation.json

Works with both manifest schemas: the r1/bs4 manifest (written before prepare_variants.py took
--experiment) has no experiment/original_bullets/random_drop_counts fields, so those are derived
from the condition list; when the fields exist they are cross-checked. For r1_bs4 the original hash
must also equal the independently recorded R1_SHA256.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import re

from prepare_variants import parse_playbook, sha256, R1_SHA256

FINER = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Experiment:
    root: Path
    experiment: str
    source_sha256: str
    original_rules: int
    drop10: int
    drop60: int
    manifest: dict

    @property
    def label(self):
        """Human-readable name used in notes, e.g. r1_bs4 -> r1/bs4."""
        return self.experiment.replace('_', '/')

    @property
    def source_rel(self):
        """original.txt as recorded in metadata: relative to ace-finer/ when inside it."""
        return rel(self.root / 'original.txt')

    def run_name(self, condition):
        return f'pbabl_{self.experiment}_{condition}'


def rel(path):
    path = Path(path).resolve()
    try:
        return str(path.relative_to(FINER))
    except ValueError:
        return str(path)


def _prefix(condition, run_name):
    m = re.fullmatch(r'pbabl_(.+)_' + re.escape(condition), run_name)
    return m[1] if m else None


def load(root):
    root = Path(root).resolve()
    if not (root / 'run_manifest.json').exists() or not (root / 'original.txt').exists():
        raise SystemExit(f'STOP: {root} is not a prepared experiment directory (needs run_manifest.json and '
                         'original.txt from prepare_variants.py)')
    manifest = json.loads((root / 'run_manifest.json').read_text())
    conds = {c['condition']: c for c in manifest['conditions']}
    source = (root / 'original.txt').read_bytes()
    problems = []
    names = {_prefix(c, r['run_name']) for c, r in conds.items()}
    experiment = names.pop() if len(names) == 1 else None
    if experiment is None:
        problems.append('run names in run_manifest.json do not share one pbabl_<experiment>_ prefix')
    if manifest.get('experiment', experiment) != experiment:
        problems.append('run_manifest.json experiment field disagrees with its run names')
    if manifest['source_sha256'] != sha256(source):
        problems.append('original.txt does not match run_manifest.json source_sha256')
    if experiment == 'r1_bs4' and sha256(source) != R1_SHA256:
        problems.append('r1_bs4 original.txt does not match the recorded R1_SHA256')
    rules = sum(1 for b in parse_playbook(source) if b.id)
    for need in ('original_s1', 'random_drop_10_s1', 'random_drop_60_s1'):
        if need not in conds:
            problems.append(f'{need} missing from run_manifest.json')
    if problems:
        raise SystemExit('STOP: experiment directory check failed:\n  - ' + '\n  - '.join(problems))
    if manifest.get('original_bullets', rules) != rules or conds['original_s1']['bullets'] != rules:
        problems.append('rule count of original.txt disagrees with run_manifest.json')
    drops = {}
    for kind in ('random_drop_10', 'random_drop_60'):
        counts = set()
        for c in conds:
            if c.startswith(kind + '_s'):
                t = json.loads((root / c / 'transformation.json').read_text())
                if t['source_sha256'] != sha256(source) or sha256((root / c / 'playbook.txt').read_bytes()) != t['output_sha256']:
                    problems.append(f'{c} playbook/transformation does not match original.txt')
                counts.add(t['deleted_count'])
                counts.add(rules - conds[c]['bullets'])
        if 'random_drop_counts' in manifest:
            counts.add(manifest['random_drop_counts'][kind])
        if len(counts) != 1:
            problems.append(f'{kind} deletion counts disagree: {sorted(counts)}')
        drops[kind] = counts.pop() if counts else None
    for c, r in conds.items():
        if c.startswith('original_s') and r['sha256'] != sha256(source):
            problems.append(f'{c} is not identical to original.txt')
    if problems:
        raise SystemExit('STOP: experiment directory check failed:\n  - ' + '\n  - '.join(problems))
    return Experiment(root=root, experiment=experiment, source_sha256=sha256(source), original_rules=rules,
                      drop10=drops['random_drop_10'], drop60=drops['random_drop_60'], manifest=manifest)


def check_source(exp, source_path):
    """A --source given explicitly must be the experiment's original.txt (same bytes)."""
    data = Path(source_path).read_bytes()
    if sha256(data) != exp.source_sha256:
        raise SystemExit(f'STOP: {source_path} is not the original playbook of experiment {exp.experiment}')
    return data


def record_skip(root, entry):
    """Add one entry to skipped_conditions.json (targeted and dedup may both skip in one experiment).

    Idempotent: an identical entry is a no-op; a different entry for the same condition is refused.
    """
    from prepare_variants import json_bytes, SCHEMA_VERSION
    path = Path(root) / 'skipped_conditions.json'
    data = json.loads(path.read_text()) if path.exists() else dict(schema_version=SCHEMA_VERSION, skipped=[])
    same = [s for s in data['skipped'] if s['condition'] == entry['condition']]
    if same:
        if same[0] != entry:
            raise ValueError(f'Refusing to overwrite a different skip record for {entry["condition"]}')
        return
    data['skipped'].append(entry)
    path.write_bytes(json_bytes(data))
