"""
Split the dataset into train / test / valid (80 / 10 / 10).

    python 06_split_dataset.py csd_clean.xyz md_labeled.xyz -o split

The input files are joined in the given order, the indices are shuffled with
np.random.default_rng(20260606), the first 80% go to train, the next 10% to
test and the rest to valid.
"""
import argparse
from pathlib import Path

import numpy as np

from utils import read_xyz, write_xyz


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("-o", "--outdir", default="split")
    parser.add_argument("--seed", type=int, default=20260606)
    args = parser.parse_args()

    frames = []
    for f in args.files:
        frames += list(read_xyz(f))

    n = len(frames)
    n_train, n_test = int(0.8 * n), int(0.1 * n)
    idx = np.arange(n)
    np.random.default_rng(args.seed).shuffle(idx)

    parts = {
        "train": idx[:n_train],
        "test": idx[n_train:n_train + n_test],
        "valid": idx[n_train + n_test:],
    }
    outdir = Path(args.outdir)
    for name, ids in parts.items():
        write_xyz(outdir / f"{name}.xyz", (frames[i] for i in ids))
        np.savetxt(outdir / f"{name}_index.txt", ids, fmt="%d")
        print(f"{name}: {len(ids)}")


if __name__ == "__main__":
    main()
