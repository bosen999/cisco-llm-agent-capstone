#!/usr/bin/env python3
"""Generate the Part B playbook variants of one experiment: targeted drop (from val250 calibration) and
deduplication.

EXP is an experiment directory prepared by prepare_variants.py (e.g. results/playbook_ablation/r3_bs20).
Its run_manifest.json and original.txt give the frozen original and the random_drop_60 count, which is
the targeted deletion count; --source defaults to EXP/original.txt and must be identical to it.

Reuses the shared lossless parser and deletion function from prepare_variants.py; never edits
rule text or counts and never deletes line by line.

dedup (run with the ACE venv, which has sentence-transformers):
  1. exact duplicates: identical stripped rule bodies (auto-confirmed);
  2. near-duplicate candidates: all-mpnet-base-v2 embeddings of each rule body, L2-normalised,
     cosine >= threshold (0.90, fixed before any test results were inspected);
  3. manual review: every candidate pair needs a recorded confirm/reject decision (--decisions);
  4. each confirmed group keeps its earliest rule in original order; the others are deleted.

  Screen only (prints candidates, writes nothing):
    ~/ace-finer-team/.venv/bin/python scripts/playbook_ablation/prepare_targeted_dedup.py dedup --output EXP
  Generate after review (re-running with --decisions dedup_review.json reproduces the files):
    ... dedup --output EXP --decisions DECISIONS.json
  If the screen finds no exact duplicates and no candidates, there is nothing to review: record the
  skip with
    ... dedup --output EXP --write

targeted (stdlib only; after run_calibration.py references reports status "complete"):
    python3 scripts/playbook_ablation/prepare_targeted_dedup.py targeted --output EXP
  (--references defaults to EXP/calibration/reference_counts.json)
  K = random_drop_60 count of EXP, U = rules never referenced on val250:
    U >= K: delete K sampled from U (seed 101); controls = random_drop_60_s1..s3 (already prepared)
    0 < U < K: delete all U; writes random_drop_matched_<U>_s1..s3 (seeds 101-103) as controls
    U = 0: no targeted variant; skip recorded in skipped_conditions.json
  Always writes pruned_used_only.txt(+.transformation.json) for later use (not evaluated).
"""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_variants import parse_playbook, transform, sha256, json_bytes, write_once, SCHEMA_VERSION
import ablation_config

EMBEDDING_MODEL = 'sentence-transformers/all-mpnet-base-v2'
THRESHOLD = 0.90
DEDUP_CRITERIA = ('Confirm only if both rules have the same applicability conditions, the same financial '
                  'meaning and the same output labels; otherwise reject.')


def bullets_of(source):
    return [b for b in parse_playbook(source) if b.id]


def embed(texts):
    """Return (normalised embeddings, method record). Imported lazily: only dedup needs torch."""
    import numpy as np
    import sentence_transformers
    import torch
    from huggingface_hub import scan_cache_dir
    model = sentence_transformers.SentenceTransformer(EMBEDDING_MODEL, device='cpu')
    vectors = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True,
                           show_progress_bar=False, batch_size=32)
    revision = next((r.commit_hash for repo in scan_cache_dir().repos if repo.repo_id == EMBEDDING_MODEL
                     for r in repo.revisions), None)
    method = dict(embedding_model=EMBEDDING_MODEL, model_revision=revision, device='cpu',
                  sentence_transformers=sentence_transformers.__version__, torch=torch.__version__,
                  numpy=np.__version__,
                  text_field='rule body after " :: " (continuation lines included), surrounding whitespace '
                             'stripped; IDs, sections and helpful/harmful counts are not embedded',
                  similarity='cosine similarity of L2-normalised embeddings, all rule pairs',
                  threshold=THRESHOLD, threshold_rule='candidate if cosine >= threshold',
                  threshold_fixed_before_test_results=True,
                  threshold_source='team plan initial value; also ACE BulletpointAnalyzer default')
    return vectors, method


def screen(source):
    bl = bullets_of(source)
    texts = [b.body.strip() for b in bl]
    exact = [[bl[i].id for i in range(len(bl)) if texts[i] == t] for t, c in Counter(texts).items() if c > 1]
    vectors, method = embed(texts)
    sims = vectors @ vectors.T
    candidates = []
    for i in range(len(bl)):
        for j in range(i + 1, len(bl)):
            if sims[i, j] >= THRESHOLD and texts[i] != texts[j]:
                candidates.append(dict(
                    pair=f'{bl[i].id}|{bl[j].id}', ids=[bl[i].id, bl[j].id],
                    positions=[i + 1, j + 1], sections=[bl[i].section, bl[j].section],
                    counts=[list(bl[i].counts), list(bl[j].counts)],
                    cosine=round(float(sims[i, j]), 4)))
    candidates.sort(key=lambda c: (-c['cosine'], c['positions']))
    return bl, exact, candidates, method


def groups_from(bl, pairs):
    """Union confirmed pairs; keep the earliest rule of each group."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x
    for a, b in pairs:
        parent[find(a)] = find(b)
    order = {b.id: k for k, b in enumerate(bl)}
    members = {}
    for x in parent:
        members.setdefault(find(x), []).append(x)
    groups = []
    for ids in members.values():
        ids.sort(key=order.get)
        groups.append(dict(ids=ids, retained_id=ids[0], deleted_ids=ids[1:]))
    groups.sort(key=lambda g: order[g['retained_id']])
    return groups


def dedup(source_path, decisions_path, output, write=False):
    exp = ablation_config.load(output)
    source = ablation_config.check_source(exp, source_path or exp.root / 'original.txt')
    bl, exact, candidates, method = screen(source)
    if not decisions_path and not write:
        print(json.dumps(dict(exact_duplicate_groups=exact, candidates=candidates, method=method), indent=2))
        return None
    if decisions_path:
        review = json.loads(Path(decisions_path).read_text())['manual_review']
    elif exact or candidates:
        raise ValueError('Candidates or exact duplicates found: a manual review (--decisions) is required')
    else:
        review = dict(decisions=[], reviewer=None,
                      note='no exact duplicates and no embedding candidates at the threshold; nothing to review')
    decided = {d['pair']: d for d in review['decisions']}
    expected = {c['pair'] for c in candidates}
    if set(decided) != expected:
        raise ValueError(f'Decisions must cover exactly the candidate pairs: missing {sorted(expected - set(decided))}, '
                         f'extra {sorted(set(decided) - expected)}')
    if any(d['decision'] not in ('confirm', 'reject') or not d.get('reason') for d in decided.values()):
        raise ValueError('Each decision needs confirm/reject and a reason')
    confirmed = [tuple(p.split('|')) for p, d in decided.items() if d['decision'] == 'confirm']
    confirmed += [(g[0], x) for g in exact for x in g[1:]]
    groups = groups_from(bl, confirmed)
    deleted = [b.id for b in bl if any(b.id in g['deleted_ids'] for g in groups)]
    in_groups = sum(len(g['ids']) for g in groups)
    n = len(bl)
    for c in candidates:
        c['decision'] = decided[c['pair']]['decision']
    record = dict(
        schema_version=SCHEMA_VERSION, source=exp.source_rel, source_sha256=sha256(source), original_bullets=n,
        method=method, review_criteria=DEDUP_CRITERIA,
        exact_duplicate_groups=exact, exact_duplicate_policy='identical stripped bodies are auto-confirmed',
        candidates=candidates, manual_review=review, confirmed_groups=groups,
        retention_rule='keep the earliest rule of each confirmed group in original order; delete the other '
                       'complete rules; no merging, rewriting or count changes',
        deleted_ids=deleted, deleted_count=len(deleted),
        distinct_rules_in_confirmed_groups=in_groups,
        group_coverage=in_groups / n, deletion_fraction=len(deleted) / n,
        script_sha256=sha256(Path(__file__).read_bytes()),
        outcome='variant generated' if deleted else 'no confirmed duplicates; dedup evaluation skipped')
    root = exp.root
    earlier = (root / 'dedup_s1' / 'transformation.json').exists()
    if not deleted and earlier:
        k = json.loads((root / 'dedup_s1' / 'transformation.json').read_text())['deleted_count']
        record['outcome'] = ('no confirmed duplicates after review revision; dedup condition skipped. dedup_s1 was '
                             f'evaluated under the earlier review ({k} rule{"s" * (k != 1)} deleted) and is kept as a '
                             f'{"single-rule" if k == 1 else f"{k}-rule"} deletion sensitivity result; its review is '
                             'dedup_s1/dedup_review_at_evaluation.json')
    review_bytes = json_bytes(record)
    write_once(root / 'dedup_review.json', review_bytes)
    if not deleted:
        skip = dict(condition='dedup_s1' if not earlier else 'dedup (planned condition)',
                    reason='no confirmed duplicate rules after manual review',
                    exact_duplicate_groups=len(exact), embedding_candidates=len(candidates),
                    confirmed_pairs=0, dedup_review='dedup_review.json', dedup_review_sha256=sha256(review_bytes))
        if earlier:
            skip['note'] = record['outcome']
        ablation_config.record_skip(root, skip)
        print('No confirmed duplicates: skip recorded in skipped_conditions.json; no new dedup variant written.')
        return record
    data, meta = transform(source, 'drop_ids', deleted_ids=deleted)
    meta.update(condition='dedup_s1', method='manual-reviewed embedding deduplication', source=exp.source_rel,
                dedup_review='dedup_review.json', dedup_review_sha256=sha256(review_bytes),
                embedding_model=EMBEDDING_MODEL, model_revision=method['model_revision'], threshold=THRESHOLD,
                confirmed_groups=groups, retained_ids=[b.id for b in bl if b.id not in set(deleted)],
                group_coverage=record['group_coverage'],
                parser_sha256=sha256((Path(__file__).parent / 'prepare_variants.py').read_bytes()),
                script_sha256=record['script_sha256'],
                note='s1 denotes the first evaluation; dedup is deterministic and has no seed')
    write_once(root / 'dedup_s1' / 'playbook.txt', data)
    write_once(root / 'dedup_s1' / 'transformation.json', json_bytes(meta))
    return record


SEEDS = (101, 102, 103)


def targeted(source_path, references_path, output):
    """Targeted drop from val250 never-referenced rules, plus the later-use pruned file.

    K = the experiment's random_drop_60 deletion count (266 for r1/bs4's 443 rules).
    U >= K: delete K sampled without replacement (seed 101) from the U rules; controls = random_drop_60.
    0 < U < K: delete all U; generate random_drop_matched_<U>_s1..s3 (seeds 101-103) as controls.
    U = 0: no targeted variant; record the skip.
    """
    import random
    exp = ablation_config.load(output)
    source = ablation_config.check_source(exp, source_path or exp.root / 'original.txt')
    k = exp.drop60
    references_path = references_path or exp.root / 'calibration' / 'reference_counts.json'
    ref_bytes = Path(references_path).read_bytes()
    ref = json.loads(ref_bytes)
    if ref['status'] != 'complete' or ref['still_broken_indices'] or ref['valid_reference_samples'] != 250:
        raise ValueError('Calibration coverage incomplete: targeted selection is blocked')
    if ref['source_sha256'] != sha256(source):
        raise ValueError('reference_counts.json was computed for a different playbook')
    if ref.get('targeted_drop_count', k) != k:
        raise ValueError('reference_counts.json was written for a different targeted deletion count')
    bl = bullets_of(source)
    order = [b.id for b in bl]
    never = ref['never_referenced_ids']
    if never != [i for i in order if ref['per_rule_sample_counts'][i] == 0] or len(never) != ref['U']:
        raise ValueError('never_referenced_ids inconsistent with per-rule counts')
    u = len(never)
    root = exp.root
    cal = root / 'calibration'
    provenance = dict(reference_counts='calibration/reference_counts.json', reference_counts_sha256=sha256(ref_bytes),
                      calibration_summary_sha256=sha256((cal / 'summary.json').read_bytes()),
                      calibration_data_sha256=ref['data_sha256'], calibration_valid_samples=ref['valid_reference_samples'],
                      U=u, candidate_ids=never)
    common = dict(source=exp.source_rel, parser_sha256=sha256((Path(__file__).parent / 'prepare_variants.py').read_bytes()),
                  script_sha256=sha256(Path(__file__).read_bytes()))
    # Later-use pruned file: delete every never-referenced rule (not evaluated this round).
    data, meta = transform(source, 'drop_ids', deleted_ids=never)
    meta.update(common, condition='pruned_used_only', method='delete all rules never referenced on val250',
                selection=provenance, evaluated_this_round=False,
                note='identical to the original' if u == 0 else f'for Part 3; not evaluated in {exp.label} round 1')
    write_once(root / 'pruned_used_only.txt', data)
    write_once(root / 'pruned_used_only.transformation.json', json_bytes(meta))
    if u == 0:
        ablation_config.record_skip(root, dict(
            condition='targeted_drop_s1', reason='no never-referenced rules on val250 (U = 0)', U=0,
            reference_counts_sha256=provenance['reference_counts_sha256']))
        return dict(U=0, outcome='targeted skipped')
    if u >= k:
        deleted = random.Random(SEEDS[0]).sample(never, k)
        controls = [f'random_drop_60_s{n}' for n in (1, 2, 3)]
        method = f'delete {k} rules sampled without replacement (seed {SEEDS[0]}) from the U never-referenced rules'
    else:
        deleted = list(never)
        controls = [f'random_drop_matched_{u}_s{n}' for n in (1, 2, 3)]
        method = 'delete all U never-referenced rules'
        for name, seed in zip(controls, SEEDS):
            cdata, cmeta = transform(source, 'random_drop', seed=seed, drop_count=u)
            cmeta.update(common, condition=name, method=f'uniform random drop of U = {u} rules, matched to targeted_drop_s1')
            write_once(root / name / 'playbook.txt', cdata)
            write_once(root / name / 'transformation.json', json_bytes(cmeta))
    control_hashes = {}
    for name in controls:
        if not (root / name / 'transformation.json').exists():
            raise ValueError(f'control {name} has not been prepared in {root}')
        t = json.loads((root / name / 'transformation.json').read_text())
        if t['deleted_count'] != len(deleted):
            raise ValueError(f'{name} deletes {t["deleted_count"]}, not {len(deleted)}')
        control_hashes[name] = t['output_sha256']
    data, meta = transform(source, 'drop_ids', deleted_ids=deleted)
    meta.update(common, condition='targeted_drop_s1', method=method, seed=SEEDS[0] if u >= k else None,
                selection=provenance, selected_deleted_ids_in_sample_order=deleted,
                retained_ids=[i for i in order if i not in set(deleted)],
                never_referenced_retained=[i for i in never if i not in set(deleted)],
                controls=controls, control_playbook_sha256=control_hashes,
                note='s1 denotes the first evaluation of this targeted selection')
    write_once(root / 'targeted_drop_s1' / 'playbook.txt', data)
    write_once(root / 'targeted_drop_s1' / 'transformation.json', json_bytes(meta))
    return dict(U=u, deleted_count=len(deleted), output_bullets=meta['output_bullets'], controls=controls,
                targeted_sha256=meta['output_sha256'], pruned_used_only_bullets=len(order) - u)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('dedup')
    d.add_argument('--output', required=True, help='experiment directory, e.g. results/playbook_ablation/r3_bs20')
    d.add_argument('--source', help='default: <output>/original.txt (must be identical to it)')
    d.add_argument('--decisions', help='JSON with a "manual_review" block; omit to screen only')
    d.add_argument('--write', action='store_true', help='record the outcome when there is nothing to review')
    t = sub.add_parser('targeted')
    t.add_argument('--output', required=True, help='experiment directory, e.g. results/playbook_ablation/r3_bs20')
    t.add_argument('--source', help='default: <output>/original.txt (must be identical to it)')
    t.add_argument('--references', help='default: <output>/calibration/reference_counts.json')
    a = ap.parse_args()
    if a.cmd == 'targeted':
        print(json.dumps(targeted(a.source, a.references, a.output), indent=2))
        raise SystemExit(0)
    rec = dedup(a.source, a.decisions, a.output, a.write)
    if rec:
        print(json.dumps({k: rec[k] for k in ('deleted_ids', 'deleted_count', 'distinct_rules_in_confirmed_groups',
                                              'group_coverage', 'deletion_fraction', 'outcome')}, indent=2))
