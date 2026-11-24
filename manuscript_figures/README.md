# NEP-EM26 manuscript figures and analysis scripts

This directory accompanies the manuscript version identified by Git commit `fdee2e3`. The plotting programs read the included figure data on a CPU. Python 3.12.10 was used for verification. On systems with Arial installed, the programs use it. Liberation Sans and DejaVu Sans are supported fallbacks.

## Run the figures

From this directory, use a virtual environment and run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python render.py
```

Outputs go in `figures/`. To render just the timing figure, use `python render.py --group 5`. The `--output-dir` option selects a different destination. Run `python render.py --help` for the available groups.

| Manuscript figure | Group | Script | Inputs under `source_data/` and outputs |
|---|---|---|---|
| 1 | 1 | `scripts/fig1.py` | `parity_points.npz` contains the DFT and model coordinates in drawing order and a color-group index for each point. The script computes the three RMSE annotations. |
| 2 and S2 | 2 | `scripts/fig2_s2.py` | `static_energy.csv` contains volume ratios and relative energies in eV per atom. Each figure uses its own parameter-set column selection and axis layout. |
| 3, S3, S4 and S5 | 3 | `scripts/fig3_s3_s4_s5.py` | `rdf.csv` provides the plotted radial distribution curves. `energy.csv` provides the relative energy series used for the centered running mean in S5. |
| 5 | 5 | `scripts/fig5.py` | `timing_summary.csv` gives the means and 95% confidence half-widths in milliseconds per step for the two implementations. |
| 6 | 6 | `scripts/fig6.py` | Assembles the two manuscript PNG strips in `assets/` at their original resolution. Also draws standalone panels b and c from `pca_scores.csv.gz` and `pca_variance.csv`, and exports counts by source and dataset split. Panels a, d and e are supplied as artwork. |
| S1 | S1 | `scripts/fig_s1.py` | `binned_errors.csv` provides the frame counts and mean validation errors for each bin. Energy and force colorbars display meV per atom and meV per angstrom, respectively. |

Figure numbers follow the manuscript. Figures 4 and S6 and the Table 2 analysis are outside this collection. The PDF renderings can vary slightly with the font files and Matplotlib backend. The assembled Figure 6 PNG preserves the manuscript pixels.

## Additional analysis and diagnostic plots

- `python scripts/timing_statistics.py --output-dir figures` reconstructs the Figure 5 summary from the 260 process repeats in `timing_trials.csv`. It computes time per step for each repeat, then a two-sided Student t interval for each group of ten.
- `python scripts/plot_diagnostics.py loss loss.out figures/loss.pdf` draws total loss and the test-set energy, force and virial losses from a ten-column log.
- `python scripts/plot_diagnostics.py hist observations.csv figures/distribution.pdf --column deviation` draws a normalized histogram from an existing CSV column. The last two commands use files supplied by the user.

The `config_id` in the PCA table identifies a configuration in the plotting table. The `split` and `type` columns provide the group assignments used for counts. The parity archive contains only plot coordinates and one color-group index per point. The two tables have different row granularities.

The SHA-256 digest of each distributed file is listed in `SHA256SUMS`. On systems with GNU coreutils, run `sha256sum -c SHA256SUMS` from this directory.
