#!/usr/bin/env python3
"""Step 4 of the small-model ladder: GPT-5 mini rewrites a trained playbook into ~20 short
imperative rules for a weaker executor. One generation; the output is frozen and committed.

Usage (from the shared repo's ace-finer directory, with the ACE venv for the openai package):
  "$ACE_DIR/.venv/bin/python" scripts/small_model/compress_playbook.py \
      --source results/playbook_ablation/r1_bs4/original.txt \
      --out results/small_model/playbooks/r1bs4_compressed

Reads OPENAI_API_KEY from $ACE_DIR/.env. Writes playbook.txt, transformation.json, prompt.txt and
response.json, and refuses to overwrite an existing output folder.
"""
import argparse, hashlib, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path

PROMPT = """You are editing a playbook of rules that a model uses for FiNER, a financial tagging task.
In each question the model reads a sentence from a 10-K/10-Q filing and must choose, for each numeric
entity in the sentence, the correct US GAAP XBRL tag from a given list of tag options.

The playbook below was learned by a strong model. It is long, repetitive and full of detail. Rewrite it
into about {n} rules for a much weaker model that has limited reasoning ability and a short attention span.

Requirements:
- Write {n} rules (between {lo} and {hi}). Order them from most to least broadly useful.
- Each rule is one short imperative sentence or two, at most 40 words, starting with a verb.
- Keep the concrete knowledge that matters most: specific wording -> tag mappings, units, and the most
  common confusions between similar tags. Name XBRL tags exactly as they appear in the playbook.
- Merge overlapping rules. Drop rule IDs (such as err-00011), helpful/harmful counts, examples, code and
  long explanations.
- The weaker model must give exactly one tag per numeric entity in its final answer. Leave out every
  instruction about emitting several candidates or top-2 lists, review flags, rationales, audit notes or
  extra output fields, even if the playbook contains them.
- Write in plain words. Avoid parser jargon such as dependency paths, governors or confidence scores.
- Use only what is in the playbook; do not add new knowledge.

Return JSON only: {{"rules": ["rule 1", "rule 2", ...]}}

PLAYBOOK:
{playbook}
"""

def sha256(b):
    return hashlib.sha256(b).hexdigest()

def env_key(ace_dir):
    for line in (Path(ace_dir) / '.env').read_text().splitlines():
        if line.startswith('OPENAI_API_KEY='):
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    sys.exit('no OPENAI_API_KEY in $ACE_DIR/.env')

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--source', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--n', type=int, default=20)
ap.add_argument('--model', default='gpt-5-mini')
ap.add_argument('--max_tokens', type=int, default=32000)
a = ap.parse_args()

src, out = Path(a.source), Path(a.out)
if out.exists():
    sys.exit(f'STOP: {out} already exists; the compressed playbook is generated once and kept')
source = src.read_bytes()
lo, hi = a.n - 5, a.n + 5
prompt = PROMPT.format(n=a.n, lo=lo, hi=hi, playbook=source.decode())

from openai import OpenAI
client = OpenAI(api_key=env_key(os.environ.get('ACE_DIR') or sys.exit('set ACE_DIR')))
t0 = time.time()
# gpt-5 models only accept the default temperature, so none is sent (same as patch 01)
resp = client.chat.completions.create(
    model=a.model, messages=[{'role': 'user', 'content': prompt}],
    response_format={'type': 'json_object'}, max_completion_tokens=a.max_tokens)
text = resp.choices[0].message.content or ''
try:
    rules = [r.strip() for r in json.loads(text)['rules'] if r.strip()]
except Exception as e:
    sys.exit(f'STOP: could not parse the response ({e}); nothing written. Response start: {text[:300]!r}')
if not lo <= len(rules) <= hi:
    sys.exit(f'STOP: got {len(rules)} rules, outside {lo}-{hi}; nothing written')

# Same layout as ACE playbooks (and Part 2's tag_strip variant): section header, then "[id] :: rule".
pb = '## STRATEGIES & INSIGHTS\n\n' + ''.join(f'[cmp-{i:05d}] :: {r}\n' for i, r in enumerate(rules, 1))
out.mkdir(parents=True)
(out / 'playbook.txt').write_text(pb)
(out / 'prompt.txt').write_text(PROMPT)
(out / 'response.json').write_text(json.dumps({'content': text, 'model': resp.model,
    'finish_reason': resp.choices[0].finish_reason, 'usage': resp.usage.model_dump() if resp.usage else None},
    indent=2, ensure_ascii=False) + '\n')
meta = dict(condition='compressed', method='GPT-5 mini rewrites the playbook into ~N short imperative rules '
            'for a weaker executor; one generation, frozen', source=str(src), source_sha256=sha256(source),
            output_sha256=sha256(pb.encode()), output_bullets=len(rules), target_rules=a.n,
            model=a.model, response_model=resp.model, prompt_template_sha256=sha256(PROMPT.encode()),
            max_completion_tokens=a.max_tokens, generated_at_utc=datetime.now(timezone.utc).isoformat(),
            seconds=round(time.time() - t0, 1), script_sha256=sha256(Path(__file__).read_bytes()))
(out / 'transformation.json').write_text(json.dumps(meta, indent=2, sort_keys=True) + '\n')
print(f'wrote {out}/playbook.txt: {len(rules)} rules, {len(pb)} chars')
print(pb)
