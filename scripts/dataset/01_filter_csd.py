"""
Filter CHNO crystal structures from CSD.

    python 01_filter_csd.py "ccdc/*/POSCAR" -o csd_selected

Order of the filters:
  1. natoms <= 500
  2. 0.5 < min distance < 2.5 A
  3. only C, H, N, O
  4. remove duplicates (StructureMatcher, compared only within the same
     atom count and composition)
  5. density > 0.8 g/cm^3
"""
import argparse
import glob
from collections import Counter, defaultdict
from pathlib import Path

from ase.io import read
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.io.ase import AseAtomsAdaptor
from tqdm import tqdm

from utils import CHNO, density, min_distance, write_csv, write_xyz


def get_name(path):
    path = Path(path)
    return path.parent.name if path.name in ("POSCAR", "CONTCAR") else path.stem


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pattern")
    parser.add_argument("-o", "--outdir", default="csd_selected")
    parser.add_argument("--max-atoms", type=int, default=500)
    parser.add_argument("--dmin", type=float, default=0.5)
    parser.add_argument("--dmax", type=float, default=2.5)
    parser.add_argument("--min-density", type=float, default=0.8)
    args = parser.parse_args()

    files = sorted(glob.glob(args.pattern))
    sm = StructureMatcher(ltol=0.15, stol=0.25, angle_tol=5, primitive_cell=True,
                          scale=True, attempt_supercell=False, allow_subset=False)

    groups = defaultdict(list)  # (natoms, composition) -> [(name, structure)]
    selected, log = [], []

    for f in tqdm(files):
        name = get_name(f)
        fmt = "vasp" if Path(f).name in ("POSCAR", "CONTCAR") else None
        try:
            atoms = read(f, format=fmt)
        except Exception as e:
            log.append({"name": name, "status": "read_error", "info": str(e)})
            continue

        if len(atoms) > args.max_atoms:
            log.append({"name": name, "status": "too_many_atoms", "info": len(atoms)})
            continue

        dmin = min_distance(atoms)
        if not args.dmin < dmin < args.dmax:
            log.append({"name": name, "status": "bad_distance", "info": f"{dmin:.3f}"})
            continue

        if not set(atoms.get_chemical_symbols()) <= CHNO:
            log.append({"name": name, "status": "not_chno", "info": atoms.get_chemical_formula()})
            continue

        key = (len(atoms), atoms.get_chemical_formula())
        struct = AseAtomsAdaptor.get_structure(atoms)
        dup = next((n for n, s in groups[key] if sm.fit(s, struct)), None)
        if dup:
            log.append({"name": name, "status": "duplicate", "info": dup})
            continue
        groups[key].append((name, struct))

        rho = density(atoms)
        if rho <= args.min_density:
            log.append({"name": name, "status": "low_density", "info": f"{rho:.3f}"})
            continue

        atoms.info["name"] = name
        selected.append(atoms)
        log.append({"name": name, "status": "kept", "info": ""})

    outdir = Path(args.outdir)
    n = write_xyz(outdir / "selected.xyz", selected)
    write_csv(outdir / "log.csv", log, ["name", "status", "info"])

    print(f"input: {len(files)}  selected: {n}")
    for k, v in Counter(r["status"] for r in log).items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
