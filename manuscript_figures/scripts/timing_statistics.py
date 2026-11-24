"""Summarize the measured process repeats used for the GPU timing figure."""

import numpy as np
import pandas as pd
from scipy.stats import t
from _plot import paths


def summarize(trials):
    keys = ["atoms", "stack"]
    if trials.duplicated([*keys, "repetition"]).any():
        raise ValueError("Duplicate process repeat within a timing series")
    timings = trials[["elapsed_s", "production_steps"]]
    if not np.isfinite(timings).all().all() or (timings <= 0).any().any():
        raise ValueError("Elapsed time and number of timed steps must be positive")
    trials = trials.assign(
        ms_per_step=1000 * trials.elapsed_s / trials.production_steps
    )
    rows = trials.groupby(keys, as_index=False).ms_per_step.agg(
        n="count", mean_ms_per_step="mean", sd="std"
    )
    if (rows.n < 2).any():
        raise ValueError("Each interval requires at least two independent repeats")
    rows["ci95_half_ms"] = t.ppf(0.975, rows.n - 1) * rows.sd / np.sqrt(rows.n)
    return rows[[*keys, "mean_ms_per_step", "ci95_half_ms"]]


if __name__ == "__main__":
    inputs, output = paths(__doc__)
    summarize(pd.read_csv(inputs / "timing_trials.csv")).to_csv(
        output / "timing_summary.csv", index=False
    )
