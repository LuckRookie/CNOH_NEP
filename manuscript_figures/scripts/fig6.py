"""Assemble the final artwork and redraw the PCA panel from plotting coordinates."""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from PIL import Image
from _plot import font_family, paths


def assemble(output):
    assets = Path(__file__).resolve().parents[1] / "assets"
    with (
        Image.open(assets / "Fig6a.png") as top,
        Image.open(assets / "Fig6b-e.png") as bottom,
    ):
        if top.width != bottom.width:
            raise ValueError("The two manuscript strips have different widths")
        full = Image.new("RGB", (top.width, top.height + bottom.height))
        full.paste(top, (0, 0))
        full.paste(bottom, (0, top.height))
        full.save(output / "Fig6.png")


def plot_pca(inputs, output, scores):
    variance = (
        pd.read_csv(inputs / "pca_variance.csv")
        .set_index("component")
        .explained_variance_ratio
    )
    fig = plt.figure(figsize=(1850 / 300, 1910 / 300), dpi=300)
    ax = fig.add_axes([298 / 1850, 288 / 1910, 1476 / 1850, 1590 / 1910])
    labels = [
        ("CSD data", "#A3AEBA", 0.18, 1.4),
        ("Reactive-MD data", "#2F6DB5", 0.30, 1.8),
    ]
    handles = []
    for label, color, alpha, size in labels:
        group = scores.loc[scores.source_group == label]
        if group.empty:
            raise ValueError(f"No PCA points found for {label}")
        ax.scatter(
            group.PC1,
            group.PC2,
            color=color,
            alpha=alpha,
            s=size,
            linewidths=0,
            rasterized=True,
        )
        handles.append(
            Line2D(
                [],
                [],
                marker="o",
                linestyle="none",
                color=color,
                markersize=7,
                label=label,
            )
        )
    for spine in ax.spines.values():
        spine.set_color("#3A3F45")
        spine.set_linewidth(0.96)
    ax.tick_params(direction="out", length=4.5, width=0.96, labelsize=15.5, pad=5)
    ax.set_xticks(np.arange(-4, 7, 2))
    ax.set_yticks(np.arange(-6, 5, 2))
    ax.set_xlabel(f"PC1 ({variance.loc[1]:.1%} variance)", fontsize=15.25, labelpad=11)
    ax.set_ylabel(f"PC2 ({variance.loc[2]:.1%} variance)", fontsize=15.25, labelpad=10)
    ax.legend(
        handles=handles,
        loc="upper right",
        bbox_to_anchor=(1, 1.012),
        frameon=False,
        fontsize=15,
        handletextpad=0.3,
        labelspacing=0.5,
        borderpad=0.2,
        handlelength=0.8,
    )
    fig.savefig(output / "Fig6b.pdf")
    plt.close(fig)


def source_counts(rows, output):
    if rows.config_id.isna().any() or rows.config_id.duplicated().any():
        raise ValueError("Each configuration must occur once in the final split")
    split_counts = pd.crosstab(
        rows.source_group, rows.split, margins=True, margins_name="Total"
    )
    split_counts.to_csv(output / "Fig6_split_counts.csv")

    groups = rows.loc[rows.source_group.eq("Reactive-MD data"), "type"].value_counts()
    groups.rename("structures").to_csv(output / "Fig6c_counts.csv")
    labels = groups.rename(
        index={"CL20": "CL-20", "LLM105": "LLM-105", "FOX7": "FOX-7"}
    )
    fig, ax = plt.subplots(figsize=(3.4, 4.3), layout="constrained")
    ax.barh(labels.index, labels, color="#2F6DB5", height=0.65)
    ax.invert_yaxis()
    ax.set_xlabel("Structures")
    ax.set_xticks([0, 2000, 4000], ["0", "2,000", "4,000"])
    fig.savefig(output / "Fig6c.pdf")
    plt.close(fig)


if __name__ == "__main__":
    inputs, output = paths(__doc__)
    plt.rcParams.update(
        {
            "font.family": font_family(),
            "pdf.fonttype": 42,
            "text.color": "#1E1E1E",
            "axes.labelcolor": "#1E1E1E",
            "xtick.color": "#1E1E1E",
            "ytick.color": "#1E1E1E",
        }
    )
    assemble(output)
    scores = pd.read_csv(inputs / "pca_scores.csv.gz")
    plot_pca(inputs, output, scores)
    source_counts(scores, output)
