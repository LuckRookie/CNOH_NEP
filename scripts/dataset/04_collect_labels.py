"""
Read energy, forces and stress from finished VASP calculations.

    python 04_collect_labels.py vasp -o md_labeled.xyz

Folders without a complete result (no OUTCAR, or no energy/forces/stress,
e.g. jobs that crashed during initialization) are skipped and written to
failed.txt.
"""
import argparse
import bz2
import io
from pathlib import Path

from ase.io import read
from tqdm import tqdm

from utils import has_labels, write_xyz


def read_outcar(folder):
    if (folder / "OUTCAR").exists():
        return read(folder / "OUTCAR", index=-1, format="vasp-out")
    if (folder / "OUTCAR.bz2").exists():
        with bz2.open(folder / "OUTCAR.bz2", "rt") as f:
            return read(io.StringIO(f.read()), index=-1, format="vasp-out")
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("-o", "--output", default="labeled.xyz")
    args = parser.parse_args()

    folders = sorted(p for p in Path(args.root).iterdir() if p.is_dir())
    frames, failed = [], []
    for folder in tqdm(folders):
        try:
            atoms = read_outcar(folder)
        except Exception:
            atoms = None
        if atoms is None or not has_labels(atoms):
            failed.append(folder.name)
            continue
        atoms.info["task"] = folder.name
        atoms.info["system"] = folder.name.rsplit("_", 1)[0]
        frames.append(atoms)

    n = write_xyz(args.output, frames)
    Path(args.output).with_name("failed.txt").write_text("\n".join(failed) + "\n")
    print(f"collected: {n}  failed: {len(failed)}")


if __name__ == "__main__":
    main()
