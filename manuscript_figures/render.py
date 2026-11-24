"""Render the manuscript figures from the bundled plotting inputs."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "1": "fig1",
    "2": "fig2_s2",
    "3": "fig3_s3_s4_s5",
    "5": "fig5",
    "6": "fig6",
    "S1": "fig_s1",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--group", choices=GROUPS, help="Select one plotting script (default: all)"
    )
    parser.add_argument("--input-dir", type=Path, default=ROOT / "source_data")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "figures")
    args = parser.parse_args()
    selected = [GROUPS[args.group]] if args.group else GROUPS.values()
    for name in selected:
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / f"{name}.py"),
                "--input-dir",
                str(args.input_dir),
                "--output-dir",
                str(args.output_dir),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
