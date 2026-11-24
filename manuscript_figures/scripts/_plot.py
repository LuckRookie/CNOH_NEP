"""Shared file arguments and manuscript figure styling."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt


def paths(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "source_data",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    return args.input_dir, args.output_dir


def source_pt(effective_size):
    return effective_size * (7.2 * 72) / 372


def font_family():
    return font_manager.FontProperties(
        fname=font_manager.findfont(
            font_manager.FontProperties(
                family=["Arial", "Liberation Sans", "DejaVu Sans"]
            )
        )
    ).get_name()


def configure_matplotlib():
    face = font_family()
    plt.rcParams.update(
        {
            "font.family": face,
            "text.color": "black",
            "axes.labelcolor": "black",
            "axes.edgecolor": "black",
            "xtick.color": "black",
            "ytick.color": "black",
            "font.size": source_pt(6.5),
            "axes.labelsize": source_pt(7.5),
            "axes.titlesize": source_pt(8),
            "xtick.labelsize": source_pt(6.5),
            "ytick.labelsize": source_pt(6.5),
            "legend.fontsize": source_pt(7),
            "mathtext.fontset": "custom",
            "mathtext.rm": face,
            "mathtext.it": face + ":italic",
            "mathtext.bf": face + ":bold",
            "mathtext.default": "regular",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.dpi": 600,
            "savefig.facecolor": "white",
        }
    )


def new_figure(height_in):
    configure_matplotlib()
    return plt.figure(figsize=(7.2, height_in), facecolor="white")
