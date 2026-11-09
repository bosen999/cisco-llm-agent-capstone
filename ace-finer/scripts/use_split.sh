#!/bin/bash
# Point an ACE checkout at the shared FiNER split: train 500 / val 250 (seed 42) / full test 441.
# Copies the two subset files from ace-finer/data into the ACE data folder, checks all
# three sha256 hashes, and rewrites the "finer" entry of sample_config.json.
# Usage: ACE_DIR=/path/to/ace-finer-work bash use_split.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ACE_DIR:?set ACE_DIR to your patched ace checkout}"
cp "$HERE/../data/finer_train_500_seed42.jsonl" "$HERE/../data/finer_val_250_seed42.jsonl" eval/finance/data/
python3 - <<'PY'
import hashlib, json
D = "eval/finance/data/"
want = {
    "finer_train_500_seed42.jsonl": "d7fcd940eb623acd4eda833080b2917279132e5a699890dfdf9e76cd24a609ae",
    "finer_val_250_seed42.jsonl": "be8225cee6b8275e4dc8e48d0a69cd03d04dc1769a0663a5d8a0b577d438624b",
    "finer_test_subset_006_seed42.jsonl": "f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85",
}
for f, h in want.items():
    got = hashlib.sha256(open(D + f, "rb").read()).hexdigest()
    assert got == h, f"{f}: sha256 mismatch"
p = D + "sample_config.json"
c = json.load(open(p))
c["finer"] = {"train_data": "./" + D + "finer_train_500_seed42.jsonl",
              "val_data": "./" + D + "finer_val_250_seed42.jsonl",
              "test_data": "./" + D + "finer_test_subset_006_seed42.jsonl"}
json.dump(c, open(p, "w"), indent=4)
print("sample_config.json -> train 500 / val 250 / test 441, hashes OK")
PY
