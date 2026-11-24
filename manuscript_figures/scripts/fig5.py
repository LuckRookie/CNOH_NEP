"""Plot GPU step timings with two-sided confidence intervals."""

from _plot import paths, font_family
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter
import matplotlib._mathtext as mathtext
import pandas as pd
import numpy as np

plt.rcParams.update(
    {
        "font.family": font_family(),
        "font.size": 7.5,
        "axes.labelsize": 8.0,
        "xtick.labelsize": 7.0,
        "ytick.labelsize": 7.0,
        "legend.fontsize": 7.2,
        "axes.linewidth": 0.65,
        "axes.labelcolor": "#202020",
        "xtick.color": "#202020",
        "ytick.color": "#202020",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "mathtext.fontset": "custom",
        "mathtext.rm": font_family(),
        "mathtext.it": font_family() + ":italic",
        "mathtext.bf": font_family() + ":bold",
    }
)

STYLES = [
    ("gpumd", "NEP-EM26", "#3B8BC2", "o", "-"),
    ("lammps-kokkos", "ReaxFF", "#D55E00", "s", (0, (3.4, 1.7))),
]


def main():
    inputs, output = paths(__doc__)
    table = pd.read_csv(inputs / "timing_summary.csv")
    datasets = {}
    for stack, *_ in STYLES:
        rows = table.loc[table["stack"] == stack].sort_values("atoms")
        if rows.empty or rows.atoms.duplicated().any():
            raise ValueError(f"Missing or repeated sizes for {stack}")
        datasets[stack] = {
            "x": rows.atoms.to_numpy(),
            "y": rows.mean_ms_per_step.to_numpy(),
            "ci": rows.ci95_half_ms.to_numpy(),
        }
    mathtext.FontConstantsBase.sup1 = 0.3642621295867925
    fig, ax = plt.subplots(figsize=(3.10, 2.16))
    fig.subplots_adjust(left=0.173, right=0.975, bottom=0.205, top=0.965)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(100, 215000)
    ax.set_ylim(0.80, 245)
    ax.xaxis.set_major_locator(FixedLocator([100, 1000, 10000, 100000]))
    ax.yaxis.set_major_locator(FixedLocator([1, 10, 100]))
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
        axis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10)))
    ax.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10)))
    ax.tick_params(which="major", direction="out", length=2.8, width=0.65, pad=2.0)
    ax.tick_params(which="minor", direction="out", length=1.5, width=0.45)
    for name, spine in ax.spines.items():
        spine.set_color("#303030" if name in ("left", "bottom") else "#A0A0A0")
        spine.set_linewidth(0.65 if name in ("left", "bottom") else 0.45)
    # Keep all logarithmic tick subdivisions on both axes and remove guide lines.
    ax.grid(False)
    handles = []
    for stack, label, color, marker, ls in STYLES:
        d = datasets[stack]
        a = ax.errorbar(
            d["x"],
            d["y"],
            yerr=d["ci"],
            label=label,
            color=color,
            linestyle=ls,
            linewidth=1.05,
            marker=marker,
            markersize=3.5,
            markerfacecolor=color,
            markeredgecolor="white",
            markeredgewidth=0.35,
            capsize=1.75,
            capthick=0.70,
            elinewidth=0.75,
            zorder=3,
        )
        np.testing.assert_array_equal(a.lines[0].get_xdata(), d["x"])
        np.testing.assert_array_equal(a.lines[0].get_ydata(), d["y"])
        segments = a.lines[2][0].get_segments()
        for seg, x, y, e in zip(segments, d["x"], d["y"], d["ci"]):
            np.testing.assert_allclose(seg, [[x, y - e], [x, y + e]], rtol=1e-13)
        handles.append(
            Line2D(
                [],
                [],
                color=color,
                linestyle=ls,
                linewidth=1.05,
                marker=marker,
                markersize=3.5,
                markerfacecolor=color,
                markeredgecolor="white",
                markeredgewidth=0.35,
                label=label,
            )
        )
    ax.set_xlabel("Number of atoms", labelpad=3.4)
    ax.set_ylabel(r"Time (ms·step$^{-1}$)", labelpad=4.0)
    legend = ax.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.018, 0.995),
        frameon=True,
        framealpha=1.0,
        facecolor="white",
        edgecolor="#B0B0B0",
        fancybox=False,
        handlelength=2.0,
        handletextpad=0.65,
        borderaxespad=0.4,
        labelspacing=0.5,
    )
    legend.get_frame().set_linewidth(0.45)
    fig.savefig(output / "Fig5.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
