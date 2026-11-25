import csv
from pathlib import Path

import numpy as np
from ase.io import iread, write

CHNO = {"C", "H", "N", "O"}


def read_xyz(path):
    return iread(str(path), index=":", format="extxyz")


def write_xyz(path, frames):
    frames = list(frames)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write(str(path), frames, format="extxyz")
    return len(frames)


def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def density(atoms):
    # g/cm^3
    return 1.66054 * atoms.get_masses().sum() / atoms.get_volume()


def min_distance(atoms):
    d = atoms.get_all_distances(mic=True)
    np.fill_diagonal(d, np.inf)
    return d.min()


def has_labels(atoms):
    res = atoms.calc.results if atoms.calc else {}
    return all(res.get(k) is not None for k in ("energy", "forces", "stress"))
