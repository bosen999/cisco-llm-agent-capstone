#!/usr/bin/env python3
"""Lossless block parser and independent playbook transformations (stdlib only)."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import re

SCHEMA_VERSION = '1.0'
R1_SHA256 = '131b048f63bd57a99c09b84eb49478ec9bf7a3d847ed1800f06f1ddf43f34286'
HEADER = re.compile(r'^\[(?P<id>[a-z]+-\d{5})\](?P<tags> helpful=(?P<helpful>\d+) harmful=(?P<harmful>\d+))? :: ')
BOUNDARY = re.compile(r'^(?:## [^\r\n]+|\[[a-z]+-\d{5}\])', re.M)

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()

def write_once(path, data):
    path = Path(path)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Refusing to overwrite different content: {path}')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)

@dataclass(frozen=True)
class Block:
    raw: str
    id: str = None
    section: str = None
    helpful: int = None
    harmful: int = None
    body: str = None

    @property
    def counts(self):
        return (self.helpful, self.harmful)

def parse_playbook(data):
    """Keep literal UTF-8 spans, including newlines; headings terminate bullets.

    Public interface for B: list[Block]; raw is lossless, body includes continuation
    lines and trailing separators. Never split a bullet on a newline.
    """
    text = data.decode('utf-8') if isinstance(data, bytes) else data
    starts = [m.start() for m in BOUNDARY.finditer(text)]
    if not starts:
        raise ValueError('No sections or bullet boundaries')
    starts = sorted(set([0] + starts + [len(text)]))
    blocks, section = [], None
    for a, b in zip(starts, starts[1:]):
        raw = text[a:b]
        if raw.startswith('## '):
            section = raw.splitlines()[0]
            blocks.append(Block(raw, section=section))
        elif raw.startswith('['):
            m = HEADER.match(raw)
            if not m or section is None:
                raise ValueError('Malformed or unsectioned bullet header')
            body = raw[m.end():]
            if not body.strip():
                raise ValueError('Empty bullet body')
            blocks.append(Block(raw, m['id'], section,
                                int(m['helpful']) if m['helpful'] is not None else None,
                                int(m['harmful']) if m['harmful'] is not None else None, body))
        else:
            if raw.strip():
                raise ValueError('Unexpected text before first section')
            blocks.append(Block(raw))
    bullets = [b for b in blocks if b.id]
    if len({b.id for b in bullets}) != len(bullets):
        raise ValueError('Duplicate bullet IDs')
    if ''.join(b.raw for b in blocks) != text:
        raise AssertionError('Lossless round trip failed')
    return blocks

def transform(source, kind='original', seed=None, drop_count=0, deleted_ids=None):
    blocks = parse_playbook(source)
    bullets = [b for b in blocks if b.id]
    if any(b.helpful is None for b in bullets):
        raise ValueError('Transformations must start from tagged original')
    ids = [b.id for b in bullets]
    mapping, deleted = {}, set()
    rng = random.Random(seed)
    if kind == 'tag_shuffle':
        if seed is None:
            raise ValueError('Seed required')
        pairs = [b.counts for b in bullets]
        rng.shuffle(pairs)
        mapping = dict(zip(ids, pairs))
    elif kind == 'random_drop':
        if seed is None or not 0 <= drop_count <= len(ids):
            raise ValueError('Valid seed and drop count required')
        deleted = set(rng.sample(ids, drop_count))
    elif kind == 'drop_ids':
        deleted = set(deleted_ids or [])
        if not deleted <= set(ids):
            raise ValueError('Unknown deletion IDs')
    elif kind not in ('original', 'tag_strip'):
        raise ValueError(kind)
    output = []
    for b in blocks:
        if b.id in deleted:
            continue
        raw = b.raw
        if b.id and kind in ('tag_shuffle', 'tag_strip'):
            m = HEADER.match(raw)
            replacement = '' if kind == 'tag_strip' else ' helpful=%d harmful=%d' % mapping[b.id]
            raw = raw[:m.start('tags')] + replacement + raw[m.end('tags'):]
        output.append(raw)
    result = ''.join(output).encode('utf-8')
    remaining = [b for b in parse_playbook(result) if b.id]
    expected = [b for b in bullets if b.id not in deleted]
    assert [(b.id, b.section, b.body) for b in remaining] == [(b.id, b.section, b.body) for b in expected]
    if kind in ('original', 'random_drop', 'drop_ids'):
        assert [b.raw for b in remaining] == [b.raw for b in expected]
    if kind == 'original':
        assert result == source
    if kind == 'tag_shuffle':
        assert Counter(b.counts for b in remaining) == Counter(b.counts for b in bullets)
    if kind == 'tag_strip':
        assert all(b.counts == (None, None) for b in remaining)
    meta = dict(schema_version=SCHEMA_VERSION, transformation=kind, seed=seed,
                source_sha256=sha256(source), output_sha256=sha256(result),
                original_bullets=len(bullets), output_bullets=len(remaining),
                deleted_ids=[i for i in ids if i in deleted], deleted_count=len(deleted),
                actual_deletion_fraction=len(deleted)/len(bullets),
                changed_count_bullets=sum(b.counts != mapping[b.id] for b in bullets) if mapping else 0,
                count_mapping=[dict(id=b.id, before=list(b.counts), after=list(mapping[b.id])) for b in bullets] if mapping else [])
    return result, meta

def prepare(source_path, output, *, experiment, expected_sha256):
    source = Path(source_path).read_bytes()
    bullets = [b for b in parse_playbook(source) if b.id]
    if sha256(source) != expected_sha256:
        raise ValueError('Source playbook hash does not match expected SHA256')
    if not bullets:
        raise ValueError('Source playbook contains no rules')
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*', experiment):
        raise ValueError('Experiment name must contain only letters, digits, underscores or hyphens')
    # Nearest integer, with halves rounded up (e.g. 85 rules -> 9 at 10%).
    drop_counts = {percent: (len(bullets) * percent + 50) // 100 for percent in (10, 60)}
    root = Path(output)
    write_once(root/'original.txt', source)
    plan = []
    for kind, repeats, drop in [('original',3,0),('tag_shuffle',3,0),('tag_strip',1,0),('random_drop_10',3,drop_counts[10]),('random_drop_60',3,drop_counts[60])]:
        for n in range(1,repeats+1):
            seed = 100+n if kind in ('tag_shuffle','random_drop_10','random_drop_60') else None
            condition = f'{kind}_s{n}'
            data, meta = transform(source, 'random_drop' if kind.startswith('random_drop_') else kind, seed, drop)
            meta.update(condition=condition, source=str(source_path), parser_sha256=sha256(Path(__file__).read_bytes()))
            write_once(root/condition/'playbook.txt', data)
            write_once(root/condition/'transformation.json', json_bytes(meta))
            plan.append(dict(condition=condition, run_name=f'pbabl_{experiment}_{condition}', playbook=f'{condition}/playbook.txt', sha256=sha256(data), bullets=meta['output_bullets'], seed=seed))
    write_once(root/'run_manifest.json', json_bytes(dict(schema_version=SCHEMA_VERSION, source_sha256=sha256(source),
                experiment=experiment, original_bullets=len(bullets),
                random_drop_counts={'random_drop_10': drop_counts[10], 'random_drop_60': drop_counts[60]},
                deletion_rounding='nearest integer, halves rounded up', conditions=plan)))
    return plan

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--experiment', required=True, help='Run-name identifier, e.g. r0_bs4')
    ap.add_argument('--expected-sha256', required=True, help='Independently recorded SHA256 of the source playbook')
    a = ap.parse_args()
    print(json.dumps(prepare(a.source, a.output, experiment=a.experiment,
                             expected_sha256=a.expected_sha256), indent=2))
