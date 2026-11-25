"""
Remove structures with unphysical DFT labels.

    python 05_screen_labels.py csd_labeled.xyz -o csd_clean.xyz

A structure is kept when
  - energy per atom <= -4.0 eV
  - max atomic force <= 120 eV/A
  - all stress components in [-0.4, 1.1] eV/A^3 (compression positive)

Note: ASE uses tension positive stress, so the sign is flipped here.
"""
import argparse
from pathlib import Path

import numpy as np
from tqdm import tqdm

from utils import read_xyz, write_csv, write_xyz


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("-o", "--output", default="clean.xyz")
    parser.add_argument("--emax", type=float, default=-4.0)
    parser.add_argument("--fmax", type=float, default=120.0)
    parser.add_argument("--smin", type=float, default=-0.4)
    parser.add_argument("--smax", type=float, default=1.1)
    args = parser.parse_args()

    kept, removed = [], []
    for i, atoms in enumerate(tqdm(read_xyz(args.input))):
        e = atoms.get_potential_energy() / len(atoms)
        f = np.linalg.norm(atoms.get_forces(), axis=1).max()
        s = -atoms.get_stress()

        reason = []
        if e > args.emax:
            reason.append("energy")
        if f > args.fmax:
            reason.append("force")
        if s.min() < args.smin or s.max() > args.smax:
            reason.append("stress")

        if reason:
            removed.append({"index": i, "reason": "+".join(reason), "e_per_atom": e,
                            "fmax": f, "smin": s.min(), "smax": s.max()})
        else:
            kept.append(atoms)

    n = write_xyz(args.output, kept)
    write_csv(Path(args.output).with_suffix(".removed.csv"), removed,
              ["index", "reason", "e_per_atom", "fmax", "smin", "smax"])
    print(f"kept: {n}  removed: {len(removed)}")


if __name__ == "__main__":
    main()
