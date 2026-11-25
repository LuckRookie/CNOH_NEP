import os
from dpdispatcher import Machine, Resources, Task, Submission
from CNOH_NEP.common import CNOHNEP_PROJECT_ROOT
from pathlib import Path
import shutil
from tqdm import tqdm

def prepare_potcar(pospath):
    fen_pot_path = CNOHNEP_PROJECT_ROOT / "conf/POTCAR"
    with open(pospath, "r") as poscar_file:
        for _ in range(6):
            line = poscar_file.readline()
        line = line.strip()
        elements = line.split()
        all_pot = " "
        for element in elements:
            potcar_path = fen_pot_path / f"POTCAR_{element}"
            if not potcar_path.exists():
                raise FileNotFoundError(f"POTCAR_{element} not found in {fen_pot_path}")
            all_pot += str(potcar_path) + " "
        os.system(f"cat {all_pot} > {str(pospath.parent)}/POTCAR")


def vasp_pre(
    atoms_list: list,
    base_task_dir: Path = Path.cwd(),
    iter_message=None,
    calc_type="scf",
):
    folder_paths = []
    for atoms in tqdm(atoms_list,desc="Preparing VASP tasks"):
        task_dir = base_task_dir / f"{iter_message}_{atoms_list.index(atoms)}"
        Path(task_dir).mkdir(parents=True, exist_ok=True)
        pos_path = task_dir / "POSCAR"
        atoms.write(pos_path, format="vasp")
        prepare_potcar(pos_path)
        incar_path = task_dir / "INCAR"
        shutil.copyfile(
            str(CNOHNEP_PROJECT_ROOT / f"conf/INCAR_{calc_type}"), incar_path
        )
        folder_paths.append(str(task_dir))
    return folder_paths


def vasp_label(folders, vasp_cmds):
    task_list = []
    forward_files = ["INCAR", "POTCAR", "POSCAR"]
    backward_files = ["CONTCAR", "OUTCAR", "vasp.out"]
    machine = Machine.load_from_json(str(CNOHNEP_PROJECT_ROOT / "conf/machine.json"))
    resources = Resources.load_from_json(
        str(CNOHNEP_PROJECT_ROOT / "conf/resources.json")
    )

    for folder, vasp_cmd in zip(folders, vasp_cmds):
        task = Task(
            command=vasp_cmd,
            task_work_path=folder,
            forward_files=forward_files,
            backward_files=backward_files,
        )
        task_list.append(task)

    submission = Submission(
        work_base=str(Path.cwd()),
        machine=machine,
        resources=resources,
        task_list=task_list,
    )
    submission.run_submission()
