"""Settings for the VASP task monitor (``script/moniter.py``).

Cluster-specific settings (host, user name, credentials, remote paths) are not
stored in the repository.  Copy ``conf/monitor_machine.example.json`` to
``conf/monitor_machine.json`` (ignored by git) and fill in your own values, or
pass a file with ``--machine-config``.
"""

from CNOH_NEP.common import CNOHNEP_PROJECT_ROOT

DEFAULT_MACHINE_CONFIG = CNOHNEP_PROJECT_ROOT / "conf" / "monitor_machine.json"

JOB_CONFIG = {
    "command": 'mpirun -n ${NCPU} ${VASP_DIR}/${VASP} > vasp.log 2>&1 && echo "done" ',
    "upload_files": ["INCAR", "POSCAR", "POTCAR", "KPOINTS"],
    "download_files": [],
    "download_current_folders": True,
}
