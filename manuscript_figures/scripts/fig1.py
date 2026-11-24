"""Plot held-out energy, force and stress pairs in manuscript drawing order."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgba_array
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from _plot import paths, new_figure, source_pt

GROUPS = [
    ("CSD", "#4C566A"),
    ("cgN", "#006D77"),
    ("CL-20", "#D62828"),
    ("HNS", "#F77F00"),
    ("5AT", "#FCBF49"),
    ("LLM-105", "#2A9D8F"),
    ("DNAN", "#577590"),
    ("1HT", "#7B2CBF"),
    ("TKX50", "#43AA8B"),
    ("HMX", "#BC4749"),
    ("NTO", "#277DA1"),
    ("FOX-7", "#90BE6D"),
]
QUANTITIES = [
    ("energy", "eV·atom$^{-1}$", "meV·atom$^{-1}$", 1000, ".1f"),
    ("force", "eV·Å$^{-1}$", "meV·Å$^{-1}$", 1000, ".0f"),
    ("stress", "GPa", "GPa", 1, ".2f"),
]


def align_labels(fig, axes):
    # Superscripts change the center of a label's visible bounding box.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    energy_axis = axes[0]
    reference = energy_axis.xaxis.label.get_window_extent(renderer)
    y_gap = energy_axis.bbox.x0 - energy_axis.yaxis.label.get_window_extent(renderer).x1
    shift = energy_axis.bbox.y0 - reference.y1 - y_gap - 1.5 * fig.dpi / 72
    for ax in axes:
        label = ax.xaxis.label
        box = label.get_window_extent(renderer)
        x, y = label.get_position()
        label.set_position(
            (
                x,
                y
                + (reference.y0 + reference.y1 - box.y0 - box.y1) / (2 * ax.bbox.height)
                + shift / ax.bbox.height,
            )
        )


def main():
    inputs, output = paths(__doc__)
    fig = new_figure(2.70)
    axes = fig.subplots(1, 3)
    fig.subplots_adjust(left=0.068, right=0.840, bottom=0.185, top=0.905, wspace=0.36)
    palette = to_rgba_array([color for _, color in GROUPS])
    scatters = []
    with np.load(inputs / "parity_points.npz", allow_pickle=False) as points:
        for i, (ax, spec) in enumerate(zip(axes, QUANTITIES, strict=True)):
            quantity, unit, error_unit, scale, precision = spec
            xy = points[quantity].astype(float, copy=False)
            group_ids = points[quantity + "_group"]
            scatter = ax.scatter(
                *xy.T,
                c=palette[group_ids],
                s=7.5,
                alpha=0.5,
                linewidths=0,
                rasterized=True,
            )
            scatter.set_visible(False)
            scatters.append(scatter)
            low, high = xy.min(), xy.max()
            pad = 0.035 * (high - low)
            limits = (low - pad, high + pad)
            ax.plot(limits, limits, "--", color="#2E3440", linewidth=1)
            ax.set(xlim=limits, ylim=limits, aspect="equal")
            ax.grid(True, color="#D8DEE9", linewidth=0.6, alpha=0.8)
            ax.xaxis.set_major_locator(MaxNLocator(5, prune="both"))
            ax.yaxis.set_major_locator(MaxNLocator(5, prune="both"))
            ax.tick_params(axis="x", pad=0.3, length=2, labelsize=source_pt(4.446))
            ax.tick_params(axis="y", pad=-0.8, length=2, labelsize=source_pt(4.446))
            ax.set_xlabel(
                f"DFT {quantity} ({unit})",
                fontsize=source_pt(6.4125),
                ha="center",
                va="top",
            )
            ax.set_ylabel(
                f"NEP-EM26 {quantity} ({unit})",
                fontsize=source_pt(6.4125),
                ha="center",
                va="center",
            )
            ax.xaxis.set_label_coords(0.5, -0.22)
            ax.yaxis.set_label_coords(-0.225, 0.5)
            rmse = np.sqrt(np.mean((xy[:, 1] - xy[:, 0]) ** 2)) * scale
            ax.text(
                0.985,
                0.008,
                f"RMSE={rmse:{precision}} {error_unit}",
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=source_pt(4.7025),
            )
            ax.text(
                -0.06,
                1.08,
                "abc"[i],
                transform=ax.transAxes,
                fontsize=source_pt(7.2675),
                weight="bold",
                va="bottom",
            )
    handles = [
        Line2D([], [], marker="o", linestyle="", markersize=4, color=c, label=label)
        for label, c in GROUPS
    ]
    legend = fig.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(0.845, 0.525),
        frameon=False,
        borderaxespad=0,
        handletextpad=0.45,
        labelspacing=0.42,
        fontsize=source_pt(7),
    )
    for label in legend.get_texts():
        label.set_fontsize(source_pt(5.985))
    align_labels(fig, axes)
    for scatter in scatters:
        scatter.set_visible(True)
    fig.savefig(output / "Fig1.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
