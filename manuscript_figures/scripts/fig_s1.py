"""Plot binned validation errors in energy, force and stress."""

from _plot import paths, configure_matplotlib, source_pt
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.patches import Patch
from matplotlib.ticker import FormatStrFormatter, MaxNLocator, StrMethodFormatter
import numpy as np
import pandas as pd


def main():
    inputs, output = paths(__doc__)
    plt.rcdefaults()
    configure_matplotlib()
    binned = pd.read_csv(inputs / "binned_errors.csv")
    fields = [
        ("energy_abs_error_eV_atom", "meV·atom$^{-1}$", [0, 20, 40], "%.0f", 1000),
        ("force_frame_rmse_eV_A", "meV·Å$^{-1}$", [0, 500, 1000], "%.0f", 1000),
        ("stress_frame_rmse_GPa", "GPa", None, "%.1f", 1),
    ]
    fig = plt.figure(figsize=(7.2, 4.5))
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#e3e3e3")
    for index, (field, unit, ticks, fmt, scale) in enumerate(fields):
        x = 0.095 + 0.31 * index
        ax = fig.add_axes([x, 0.43, 0.265, 0.424])
        grid = np.full((13, 13), np.nan)
        for row in binned[binned.quantity.eq(field)].itertuples(index=False):
            if row.frame_count >= 3:
                grid[row.pressure_bin_index, row.temperature_bin_index] = (
                    row.mean_frame_error
                )
        vmax = float(np.percentile(grid[np.isfinite(grid)], 98))
        mesh = ax.pcolormesh(
            np.arange(14),
            np.arange(14),
            grid * scale,
            cmap=cmap,
            norm=Normalize(vmin=0, vmax=vmax * scale),
            shading="flat",
        )
        ax.set_xticks(np.arange(0, 13, 2) + 0.5, ["0", "1", "2", "3", "4", "5", "≥6"])
        ax.set_yticks(
            np.arange(0, 13, 2) + 0.5, ["0", "20", "40", "60", "80", "100", "≥120"]
        )
        ax.tick_params(
            labelsize=source_pt(7), width=0.8, length=3, pad=3, labelleft=index == 0
        )
        for spine in ax.spines.values():
            spine.set_linewidth(0.8)
        if index == 0:
            ax.set_ylabel("Pressure bin (GPa)", fontsize=source_pt(7.5), labelpad=6)
        cax = fig.add_axes([x, 0.23, 0.265, 0.025])
        if ticks is None:
            ticks = [
                float(v)
                for v in MaxNLocator(nbins=3).tick_values(0, vmax)
                if 0 <= v <= vmax
            ]
        cb = fig.colorbar(
            mesh,
            cax=cax,
            orientation="horizontal",
            ticks=ticks,
            format=StrMethodFormatter("{x:,.0f}")
            if index == 1
            else FormatStrFormatter(fmt),
        )
        cb.set_label(unit, fontsize=source_pt(7.5), labelpad=4)
        cb.ax.tick_params(labelsize=source_pt(7), width=0.7, length=2.5, pad=3)
        ax.text(
            0,
            1.065,
            chr(97 + index),
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=source_pt(8.5),
            fontweight="bold",
        )
    fig.supxlabel("Temperature bin (10³ K)", x=0.5375, y=0.31, fontsize=source_pt(7.5))
    fig.legend(
        handles=[
            Patch(facecolor="#e3e3e3", edgecolor="#bbbbbb", label="No data / <3 frames")
        ],
        loc="lower center",
        bbox_to_anchor=(0.5375, 0.03),
        frameon=False,
        fontsize=source_pt(7.5),
    )
    fig.savefig(output / "FigS1.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
