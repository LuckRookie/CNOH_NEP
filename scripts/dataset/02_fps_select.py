"""
Farthest point sampling of MD configurations with NEP descriptors.

Each configuration is represented by the mean of its atomic descriptors.
FPS is done separately for each input file (one file per system), or on
all frames together with --all.

    python 02_fps_select.py md/*.xyz --nep nep.txt -d 0.007 -o md_selected.xyz

Check how many frames are kept for several thresholds:

    python 02_fps_select.py md/*.xyz --nep nep.txt --all --scan 0.01 0.007 0.005
"""
import argparse
from pathlib import Path

import numpy as np
from pynep.calculate import NEP
from pynep.select import FarthestPointSample
from tqdm import tqdm

from utils import read_xyz, write_xyz


def fps(des, min_distance):
    return FarthestPointSample(min_distance=min_distance).select(des, [])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--nep", required=True)
    parser.add_argument("-d", "--min-distance", type=float, default=0.007)
    parser.add_argument("--all", action="store_true", help="sample all files together")
    parser.add_argument("--scan", nargs="+", type=float)
    parser.add_argument("-o", "--output", default="md_selected.xyz")
    args = parser.parse_args()

    systems = {}
    for f in args.files:
        name = Path(f).stem
        frames = list(read_xyz(f))
        for atoms in frames:
            atoms.info["system"] = name
        systems[name] = frames
    if args.all:
        systems = {"all": [a for frames in systems.values() for a in frames]}

    calc = NEP(args.nep)
    des = {}
    for name, frames in systems.items():
        des[name] = np.array([np.mean(calc.get_property("descriptor", a), axis=0)
                              for a in tqdm(frames, desc=name)])

    if args.scan:
        for d in args.scan:
            n = sum(len(fps(x, d)) for x in des.values())
            print(f"{d:<8} {n}")
        return

    selected = []
    for name, frames in systems.items():
        idx = fps(des[name], args.min_distance)
        selected += [frames[i] for i in idx]
        print(f"{name}: {len(idx)} / {len(frames)}")

    n = write_xyz(args.output, selected)
    print(f"total: {n}")


if __name__ == "__main__":
    main()
