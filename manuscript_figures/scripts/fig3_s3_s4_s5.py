"""Plot the manuscript RDF and energy panels from final curve tables."""

from _plot import paths, font_family
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

METHODS = [
    ("DFT", "#222222", "-", "DFT", 1.00, 1.9),
    ("nep", "#3B8BC2", "-.", "NEP-EM26", 1.65, 2.3),
    ("reaxff", "#D55E00", "--", "ReaxFF", 1.25, 2.1),
]
PAIRS = ["C-N", "C-O", "N-O", "C-H", "H-N", "H-O", "C-C", "N-N", "O-O", "H-H"]


def set_style(
    font_size: float = 11, axes_size: float = 12, legend_size: float = 10
) -> None:
    plt.rcdefaults()
    plt.rcParams.update(
        {
            "font.family": font_family(),
            "font.size": font_size,
            "axes.labelsize": axes_size,
            "legend.fontsize": legend_size,
            "pdf.fonttype": 42,
            "mathtext.fontset": "custom",
            "mathtext.rm": font_family(),
            "mathtext.it": font_family() + ":italic",
            "mathtext.bf": font_family() + ":bold",
            "axes.linewidth": 0.8,
        }
    )


def panel_label(ax: plt.Axes, label: str) -> None:
    ax.annotate(
        label,
        xy=(0, 1),
        xycoords="axes fraction",
        xytext=(-14, 4),
        textcoords="offset points",
        va="bottom",
        ha="left",
        fontweight="bold",
        fontsize=12,
        annotation_clip=False,
    )


def plot_rdf(
    ax: plt.Axes, rdf: pd.DataFrame, material: str, pair: str, legend: bool = False
) -> None:
    for method, color, linestyle, label, width, zorder in METHODS:
        q = rdf[
            (rdf.material == material) & (rdf.method == method) & (rdf.pair == pair)
        ].sort_values("r_A")
        assert len(q) == 225, (material, method, pair, len(q))
        (line,) = ax.plot(
            q.r_A,
            q.g_smooth,
            linestyle,
            color=color,
            linewidth=width,
            label=label,
            zorder=zorder,
        )
        if method == "nep":
            line.set_dashes([3.5, 1.0, 0.65, 1.0])
            line.set_dash_capstyle("butt")
    ax.tick_params(direction="in", top=True, right=True)
    for spine in ax.spines.values():
        spine.set_visible(True)
    if legend:
        ax.legend(loc="upper right", frameon=False, handlelength=1.8)


def verify_axes(fig: plt.Figure, axes: list[plt.Axes] | np.ndarray) -> None:
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax in np.asarray(axes).flat:
        box = ax.get_tightbbox(renderer)
        assert box.x0 >= 0 and box.y0 >= 0
        assert box.x1 <= fig.bbox.x1 and box.y1 <= fig.bbox.y1
        ymin, ymax = ax.get_ylim()
        for line in ax.lines:
            y = np.asarray(line.get_ydata())
            assert np.nanmin(y) >= ymin and np.nanmax(y) <= ymax
        legend = ax.get_legend()
        if legend is not None:
            legend_box = legend.get_window_extent(renderer)
            for line in ax.lines:
                points = ax.transData.transform(line.get_xydata())
                assert not any(legend_box.contains(x, y) for x, y in points)


def save(fig, output, stem):
    fig.savefig(output / f"{stem}.pdf", dpi=300)
    plt.close(fig)


def main():
    inputs, output = paths(__doc__)
    direct_rdf = pd.read_csv(inputs / "rdf.csv")
    direct_energy = pd.read_csv(inputs / "energy.csv")
    # Main Fig. 3: retain the exact display ranges used by the active figure.
    set_style(10, 11, 8)
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.75))
    fig.subplots_adjust(left=0.09, right=0.99, bottom=0.20, top=0.88, wspace=0.35)
    fig3_limits = [
        (0, 2.3728558900495007),
        (0, 6.887697306492857),
        (0, 3.6091417364923912),
    ]
    for i, (ax, pair, ylim) in enumerate(
        zip(axes, ("CHNO", "H-O", "O-O"), fig3_limits)
    ):
        plot_rdf(ax, direct_rdf, "CL20", pair, legend=(i == 0))
        ax.set(xlim=(0, 4.5), ylim=ylim, xlabel=r"$r$ (Å)", ylabel=r"$g(r)$")
        panel_label(ax, "abc"[i])
    verify_axes(fig, axes)
    save(fig, output, "Fig3")

    # SI Figs. S3 and S4: preserve the active pair-specific shared scales.
    current_pair_limits = {
        "C-N": (0, 5.415347431951),
        "C-O": (0, 14.466647497934),
        "N-O": (0, 2.486343999043),
        "C-H": (0, 6.27273030613),
        "H-N": (0, 2.893557841745),
        "H-O": (0, 6.583050852412),
        "C-C": (0, 3.733721070216),
        "N-N": (0, 16.293708406151),
        "O-O": (0, 3.330067282977),
        "H-H": (0, 2.505480990956),
    }

    set_style()
    for material, stem in (("CL20", "FigS3"), ("RDX", "FigS4")):
        fig, axes = plt.subplots(5, 2, figsize=(7.4, 9.0))
        fig.subplots_adjust(
            left=0.095, right=0.99, bottom=0.055, top=0.97, wspace=0.30, hspace=0.52
        )
        for i, (ax, pair) in enumerate(zip(axes.flat, PAIRS)):
            plot_rdf(ax, direct_rdf, material, pair, legend=(i == 0))
            ax.set(
                xlim=(0, 4.5),
                ylim=current_pair_limits[pair],
                xlabel=r"$r$ (Å)",
                ylabel=r"$g(r)$",
            )
            panel_label(ax, "abcdefghij"[i])
        verify_axes(fig, axes)
        save(fig, output, stem)

    # SI Fig. S5: energy-only layout and current common vertical scale.
    set_style()
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15))
    fig.subplots_adjust(left=0.115, right=0.985, bottom=0.205, top=0.895, wspace=0.40)
    energy_limits = (-0.1136511585030833, 1.331300219225361)
    for i, (ax, material) in enumerate(zip(axes, ("CL20", "RDX"))):
        for method, color, linestyle, label, width, zorder in METHODS:
            q = direct_energy[
                (direct_energy.material == material) & (direct_energy.method == method)
            ].sort_values("time_ps")
            assert len(q) == 2494
            smooth = q.delta_potential_eV_atom.rolling(
                25, center=True, min_periods=1
            ).mean()
            (line,) = ax.plot(
                q.time_ps,
                smooth,
                linestyle,
                color=color,
                linewidth=width,
                label=label,
                zorder=zorder,
            )
            if method == "nep":
                line.set_dashes([3.5, 1.0, 0.65, 1.0])
                line.set_dash_capstyle("butt")
        ax.set(
            xlabel="Time (ps)",
            ylabel="ΔE$_\\mathrm{pot}$ (eV·atom$^{-1}$)",
            xlim=(0, 20),
            ylim=energy_limits,
        )
        ax.tick_params(direction="in", top=True, right=True)
        panel_label(ax, "ab"[i])
        ax.legend(loc="upper right", frameon=False, handlelength=1.8)
    verify_axes(fig, axes)
    save(fig, output, "FigS5")


if __name__ == "__main__":
    main()
