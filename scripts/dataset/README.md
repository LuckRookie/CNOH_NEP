# Dataset

Scripts for building the NEP-EM26 training set. The data itself is not
included here (please contact the authors), only the processing steps.

1. `01_filter_csd.py` - select CHNO crystals from CSD (natoms, min distance,
   elements, duplicates, density)
2. `02_fps_select.py` - farthest point sampling of the reactive MD
   configurations in NEP descriptor space (min distance 0.007, per system)
3. `03_prepare_vasp.py` - prepare PBE-D3(0) single point calculations
   (`conf/INCAR_scf`)
4. `04_collect_labels.py` - collect energy, forces and stress from OUTCAR
5. `05_screen_labels.py` - remove structures with unphysical labels
6. `06_split_dataset.py` - 80/10/10 split

Requirements: ase, numpy, tqdm, pymatgen (step 1) and
[PyNEP](https://github.com/bigd4/PyNEP) (step 2, install from source).
POTCAR files are not provided.

Example:

```bash
python 01_filter_csd.py "ccdc/*/POSCAR" -o csd_selected
python 02_fps_select.py md/*.xyz --nep nep.txt -d 0.007 -o md_selected.xyz
python 03_prepare_vasp.py md_selected.xyz -o vasp --potcar /path/to/potpaw_PBE
# run VASP
python 04_collect_labels.py vasp -o md_labeled.xyz
python 05_screen_labels.py csd_labeled.xyz -o csd_clean.xyz
python 06_split_dataset.py csd_clean.xyz md_labeled.xyz -o split
```
