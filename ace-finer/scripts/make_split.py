"""Cut the shared FiNER train/val subsets used by all capstone runs.

Samples 300 of the 1000 official train samples and 150 of the 500 official val
samples with random.seed(42), without replacement, keeping the original file
order. The test set is the full official 441-sample file and is not cut.

Usage (from the ACE repo root):
    python3 /path/to/ace-finer/scripts/make_split.py /path/to/ace-finer/data
"""
import hashlib
import random
import sys

DATA = "eval/finance/data/"
OUT = sys.argv[1].rstrip("/") + "/"

random.seed(42)
for src, n, out in [
    ("finer_train_batched_1000_samples.jsonl", 300, "finer_train_300_seed42.jsonl"),
    ("finer_val_batched_500_samples.jsonl", 150, "finer_val_150_seed42.jsonl"),
]:
    lines = open(DATA + src).readlines()
    idx = sorted(random.sample(range(len(lines)), n))  # keep original order
    with open(OUT + out, "w") as f:
        f.writelines(lines[i] for i in idx)
    print(out, n, hashlib.sha256(open(OUT + out, "rb").read()).hexdigest())
