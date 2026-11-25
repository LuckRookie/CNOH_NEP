"""
Prepare VASP single point calculations, one folder per structure.

    python 03_prepare_vasp.py md_selected.xyz -o vasp --potcar /path/to/potpaw_PBE

Folders are named <system>_<i>. INCAR is copied from conf/INCAR_scf.
POTCAR is not included in this repo, --potcar should point to a folder with
POTCAR_C, POTCAR_H, ... (or C/POTCAR, H/POTCAR, ...).
"""
import argparse
import shutil
from collections import Counter
from pathlib import Path

from ase.io import write
from tqdm import tqdm

from utils import read_xyz

INCAR = Path(__file__).resolve().parents[2] / "conf" / "INCAR_scf"


def find_potcar(potcar_dir, el):
    for p in (Path(potcar_dir) / f"POTCAR_{el}", Path(potcar_dir) / el / "POTCAR"):
        if p.exists():
            return p
    raise FileNotFoundError(f"POTCAR for {el} not found in {potcar_dir}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("-o", "--outdir", default="vasp")
    parser.add_argument("--potcar", required=True)
    parser.add_argument("--incar", default=str(INCAR))
    args = parser.parse_args()

    count = Counter()
    for atoms in tqdm(read_xyz(args.input)):
        system = atoms.info.get("system", "task")
        folder = Path(args.outdir) / f"{system}_{count[system]}"
        count[system] += 1
        folder.mkdir(parents=True)

        # sort=True so that each element appears only once in POSCAR
        write(folder / "POSCAR", atoms, format="vasp", direct=True, sort=True)
        shutil.copy(args.incar, folder / "INCAR")

        elements = (folder / "POSCAR").read_text().splitlines()[5].split()
        with open(folder / "POTCAR", "wb") as f:
            for el in elements:
                f.write(find_potcar(args.potcar, el).read_bytes())

    print(dict(count))


if __name__ == "__main__":
    main()
