"""Draw the two static energy-volume comparisons using their respective manuscript layouts."""

from _plot import paths, new_figure, source_pt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, StrMethodFormatter
import matplotlib._mathtext as mathtext
import matplotlib.pyplot as plt
import pandas as pd

ORDER = ["CL20", "FOX7", "HMX", "LLM105", "PETN", "RDX", "TNT", "Tetryl"]
LABELS = {"CL20": "CL-20", "FOX7": "FOX-7", "LLM105": "LLM-105"}
COLORS = {"nep": "#3B8BC2", "reax": "#D55E00", "dft": "#20242A"}


def draw_fig2(data, output):
    potential = "liu_lg"
    fig = new_figure(4.30)
    axes = fig.subplots(2, 4)
    all_values = data[data.potential.eq(potential)][["dft", "nep", "reax"]].to_numpy()
    common_span = max(
        max(0, -all_values.min()) * 1.14 / 0.2,
        max(0, all_values.max()) * 1.14 / 0.8,
        1e-3,
    )
    common_ylim = (-0.2 * common_span, 0.8 * common_span)
    # Move the outside panel labels closer to their axes and reclaim the
    # resulting whitespace for larger panels without changing figure width.
    fig.subplots_adjust(
        left=0.075, right=0.990, bottom=0.12, top=0.88, wspace=0.20, hspace=0.34
    )
    for index, (ax, mat) in enumerate(zip(axes.ravel(), ORDER, strict=True)):
        g = data[data.system.eq(mat) & data.potential.eq(potential)].sort_values(
            "ratio"
        )
        assert len(g) == 12
        ax.plot(g.ratio, g.nep, color=COLORS["nep"], ls="-.", lw=1.45, zorder=3)
        ax.scatter(
            g.ratio,
            g.dft,
            s=14,
            facecolors="white",
            edgecolors=COLORS["dft"],
            linewidths=0.8,
            zorder=4,
        )
        ax.plot(
            g.ratio,
            g.reax,
            color=COLORS["reax"],
            ls="--",
            marker="s",
            ms=2.3,
            mfc="white",
            mew=0.7,
            lw=1.15,
            zorder=2,
        )
        ax.set(xlim=(0.58, 1.52), xticks=[0.6, 1.0, 1.5], ylim=common_ylim)
        ax.axhline(0, color="#818893", lw=0.6, zorder=0)
        ax.axvline(1.0, color="#AEB4BC", ls=":", lw=0.6, zorder=0)
        ax.grid(True, color="#D8DEE9", lw=0.5, alpha=0.45)
        ax.yaxis.set_major_locator(
            MaxNLocator(nbins=4, integer=True, min_n_ticks=3, prune="both")
        )
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}"))
        ax.tick_params(pad=1.5, labelsize=source_pt(7), width=0.9, length=3)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.9)
        ax.text(
            -0.08,
            1.045,
            chr(97 + index),
            transform=ax.transAxes,
            fontsize=source_pt(8.5),
            fontweight="bold",
            ha="left",
            va="bottom",
        )
        ax.text(
            0.20 if index == 0 else 0.50,
            0.965,
            LABELS.get(mat, mat),
            transform=ax.transAxes,
            fontsize=source_pt(8),
            ha="center",
            va="top",
            zorder=6,
        )
    handles = [
        Line2D(
            [],
            [],
            ls="",
            marker="o",
            ms=4.5,
            mfc="white",
            mec=COLORS["dft"],
            mew=0.8,
            label="DFT",
        ),
        Line2D([], [], color=COLORS["nep"], ls="-.", lw=1.45, label="NEP-EM26"),
        Line2D(
            [],
            [],
            color=COLORS["reax"],
            ls="--",
            marker="s",
            ms=3,
            mfc="white",
            mew=0.7,
            lw=1.15,
            label="ReaxFF",
        ),
    ]
    axes[0, 0].legend(
        handles=handles,
        loc="upper right",
        ncol=1,
        frameon=False,
        handlelength=2.4,
        handletextpad=0.4,
        labelspacing=0.12,
        borderpad=0.2,
        borderaxespad=0.25,
        fontsize=7.6,
        markerscale=0.78,
    )  # ~6.65 pt in the manuscript; Fig3 is 6.64 pt.
    fig.supxlabel(r"$\mathit{V}/\mathit{V}_0$", x=0.54, y=0.015, fontsize=source_pt(8))
    fig.supylabel(
        r"$\Delta \mathit{E}$ (eV·atom$^{-1}$)", x=0.012, y=0.50, fontsize=source_pt(8)
    )
    fig.savefig(output / "Fig2.pdf", facecolor="white")
    plt.close(fig)


def draw_figs2(data, output):
    potential = "strachan"
    fig = new_figure(4.30)
    axes = fig.subplots(2, 4)
    fig.subplots_adjust(
        left=0.10, right=0.985, bottom=0.145, top=0.825, wspace=0.42, hspace=0.55
    )
    for index, (ax, mat) in enumerate(zip(axes.ravel(), ORDER, strict=True)):
        g = data[data.system.eq(mat) & data.potential.eq(potential)].sort_values(
            "ratio"
        )
        assert len(g) == 12
        ax.plot(g.ratio, g.nep, color=COLORS["nep"], ls="-.", lw=1.45, zorder=3)
        ax.scatter(
            g.ratio,
            g.dft,
            s=14,
            facecolors="white",
            edgecolors=COLORS["dft"],
            linewidths=0.8,
            zorder=4,
        )
        ax.plot(
            g.ratio,
            g.reax,
            color=COLORS["reax"],
            ls="--",
            marker="s",
            ms=2.3,
            mfc="white",
            mew=0.7,
            lw=1.15,
            zorder=2,
        )
        values = g[["dft", "nep", "reax"]].to_numpy()
        span = max(
            max(0, -values.min()) * 1.14 / 0.2, max(0, values.max()) * 1.14 / 0.8, 1e-3
        )
        ax.set(
            xlim=(0.58, 1.52), xticks=[0.6, 1.0, 1.5], ylim=(-0.2 * span, 0.8 * span)
        )
        ax.axhline(0, color="#818893", lw=0.6, zorder=0)
        ax.axvline(1.0, color="#AEB4BC", ls=":", lw=0.6, zorder=0)
        ax.grid(True, color="#D8DEE9", lw=0.5, alpha=0.45)
        ax.yaxis.set_major_locator(MaxNLocator(3, prune="both"))
        ax.tick_params(pad=1.5, labelsize=source_pt(7), width=0.9, length=3)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.9)
        ax.text(
            -0.18,
            1.065,
            chr(97 + index),
            transform=ax.transAxes,
            fontsize=source_pt(8.5),
            fontweight="bold",
            ha="left",
            va="bottom",
        )
    handles = [
        Line2D(
            [],
            [],
            ls="",
            marker="o",
            ms=4.5,
            mfc="white",
            mec=COLORS["dft"],
            mew=0.8,
            label="DFT",
        ),
        Line2D([], [], color=COLORS["nep"], ls="-.", lw=1.45, label="NEP-EM26"),
        Line2D(
            [],
            [],
            color=COLORS["reax"],
            ls="--",
            marker="s",
            ms=3,
            mfc="white",
            mew=0.7,
            lw=1.15,
            label="ReaxFF",
        ),
    ]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.54, 0.995),
        ncol=3,
        frameon=False,
        handlelength=2.4,
        handletextpad=0.55,
        columnspacing=2.0,
        borderaxespad=0,
        fontsize=source_pt(7),
    )
    fig.supxlabel(r"$\mathit{V}/\mathit{V}_0$", x=0.54, y=0.015, fontsize=source_pt(8))
    fig.supylabel(
        r"$\Delta \mathit{E}$ (eV·atom$^{-1}$)", x=0.012, y=0.50, fontsize=source_pt(8)
    )
    fig.savefig(output / "FigS2.pdf", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    inputs, output = paths(__doc__)
    mathtext.FontConstantsBase.sup1 = 0.3642621295867925
    data = pd.read_csv(inputs / "static_energy.csv")
    draw_fig2(data, output)
    draw_figs2(data, output)
