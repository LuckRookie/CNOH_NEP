"""Plot a ten-column GPUMD loss log or a column of precomputed deviations."""

import argparse
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def plot_loss(source):
    table = pd.read_csv(source, sep=r"\s+", header=None, comment="#")
    if table.shape[1] != 10:
        raise ValueError("Expected ten columns in loss.out")
    fig, axes = plt.subplots(2, 2, figsize=(8, 6), layout="constrained")
    for ax, (column, label) in zip(
        axes.flat,
        [
            (1, "Total loss"),
            (7, "Energy test loss"),
            (8, "Force test loss"),
            (9, "Virial test loss"),
        ],
        strict=True,
    ):
        ax.plot(table[0], table[column])
        ax.set(xlabel="Generation", ylabel=label)
        ax.grid(alpha=0.25)
    return fig


def plot_distribution(source, column):
    values = pd.read_csv(source)[column].to_numpy(dtype=float)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("Expected a nonempty column of finite observations")
    fig, ax = plt.subplots(layout="constrained")
    ax.hist(
        values, bins=50, density=True, color="skyblue", edgecolor="black", alpha=0.7
    )
    ax.set(xlabel=column, ylabel="Probability density")
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="kind", required=True)
    loss = sub.add_parser("loss")
    hist = sub.add_parser("hist")
    hist.add_argument("--column", required=True)
    for command in (loss, hist):
        command.add_argument("input", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    fig = (
        plot_loss(args.input)
        if args.kind == "loss"
        else plot_distribution(args.input, args.column)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=300)
    plt.close(fig)
