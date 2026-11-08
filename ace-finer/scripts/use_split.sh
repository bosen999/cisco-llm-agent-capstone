#!/bin/bash
# Point an ACE checkout at the shared FiNER split: train 300 / val 150 (seed 42) / full test 441.
# Copies the two subset files from ace-finer/data into the ACE data folder, checks all
# three sha256 hashes, and rewrites the "finer" entry of sample_config.json.
# Usage: ACE_DIR=/path/to/ace-finer-work bash use_split.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ACE_DIR:?set ACE_DIR to your patched ace checkout}"
cp "$HERE/../data/finer_train_300_seed42.jsonl" "$HERE/../data/finer_val_150_seed42.jsonl" eval/finance/data/
python3 - <<'PY'
import hashlib, json
D = "eval/finance/data/"
want = {
    "finer_train_300_seed42.jsonl": "440d75597757d3eca0588d00225d2610d184e99fef9fe2a6eeb63ffbb7ea3047",
    "finer_val_150_seed42.jsonl": "d3af7baac176fa1ef626f000243f30a800a05c1a881c8f379e365c1b2bfc445a",
    "finer_test_subset_006_seed42.jsonl": "f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85",
}
for f, h in want.items():
    got = hashlib.sha256(open(D + f, "rb").read()).hexdigest()
    assert got == h, f"{f}: sha256 mismatch"
p = D + "sample_config.json"
c = json.load(open(p))
c["finer"] = {"train_data": "./" + D + "finer_train_300_seed42.jsonl",
              "val_data": "./" + D + "finer_val_150_seed42.jsonl",
              "test_data": "./" + D + "finer_test_subset_006_seed42.jsonl"}
json.dump(c, open(p, "w"), indent=4)
print("sample_config.json -> train 300 / val 150 / test 441, hashes OK")
PY
