"""Visualisation helpers for the rainfall_cleaner pipeline.

Provides a function to produce a line plot of cleaned rainfall data grouped
by region.
"""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger(__name__)


def plot_rainfall(df: pd.DataFrame, output_path: Path) -> None:
    """Save a line plot of rainfall over time, with one line per region.

    The plot is written to *output_path* as a PNG image at 160 dpi.  The
    parent directory is created automatically if it does not already exist.

    Args:
        df: A cleaned DataFrame containing at minimum the columns ``Date``
            (``datetime64``), ``Region`` (``str``), and ``Rainfall(mm)``
            (``float``).
        output_path: Destination file path for the PNG image (e.g.
            ``output/quick_plot.png``).
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 4))
    for region, subset in df.groupby("Region"):
        ax.plot(subset["Date"], subset["Rainfall(mm)"], marker="o", label=region)

    ax.set_title("Rainfall Over Time (cleaned)")
    ax.set_xlabel("Date")
    ax.set_ylabel("Rainfall (mm)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)
    logger.info("Saved rainfall plot to '%s'.", output_path)
