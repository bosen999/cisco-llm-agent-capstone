"""Cut a shared FiNER train/val subset used by all capstone runs.

Samples N_TRAIN of the 1000 official train samples and N_VAL of the 500 official
val samples with random.seed(42), without replacement, keeping the original file
order. The test set is the full official 441-sample file and is not cut.

Usage (from the ACE repo root):
    python3 /path/to/ace-finer/scripts/make_split.py /path/to/ace-finer/data N_TRAIN N_VAL
Current shared split: N_TRAIN=500, N_VAL=250.
"""
import hashlib
import random
import sys

DATA = "eval/finance/data/"
OUT = sys.argv[1].rstrip("/") + "/"
N_TRAIN, N_VAL = int(sys.argv[2]), int(sys.argv[3])

random.seed(42)
for src, n, out in [
    ("finer_train_batched_1000_samples.jsonl", N_TRAIN, f"finer_train_{N_TRAIN}_seed42.jsonl"),
    ("finer_val_batched_500_samples.jsonl", N_VAL, f"finer_val_{N_VAL}_seed42.jsonl"),
]:
    lines = open(DATA + src).readlines()
    idx = sorted(random.sample(range(len(lines)), n))  # keep original order
    with open(OUT + out, "w") as f:
        f.writelines(lines[i] for i in idx)
    print(out, n, hashlib.sha256(open(OUT + out, "rb").read()).hexdigest())
