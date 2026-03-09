"""rainfall_cleaner — production-ready pipeline for messy rainfall CSV data.

Public API
----------
clean_rainfall
    Full pipeline: load -> clean -> save.  Returns the cleaned DataFrame.

Example usage::

    from pathlib import Path
    from rainfall_cleaner import clean_rainfall

    cleaned = clean_rainfall(
        input_path=Path("data/messy_rainfall.csv"),
        output_dir=Path("output"),
    )
    print(cleaned)
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from rainfall_cleaner.cleaning import (
    clean_text_columns,
    deduplicate,
    normalize_numeric,
    parse_dates,
)
from rainfall_cleaner.io import load_raw, save_cleaned, save_summary
from rainfall_cleaner.plotting import plot_rainfall

__all__ = ["clean_rainfall"]

logger = logging.getLogger(__name__)


def clean_rainfall(input_path: Path, output_dir: Path) -> pd.DataFrame:
    """Full pipeline: load -> clean -> save.  Returns the cleaned DataFrame.

    Steps performed in order:

    1. Load the raw CSV from *input_path*.
    2. Strip whitespace and normalise text columns.
    3. Parse the ``Date`` column; drop rows with invalid dates.
    4. Normalise the ``Rainfall(mm)`` column (comma decimals, NaN imputation).
    5. Deduplicate on ``[Date_parsed, Region]`` and tidy column names.
    6. Save the cleaned CSV and a plain-text summary to *output_dir*.
    7. Save a rainfall line plot to *output_dir*.

    Args:
        input_path: Path to the raw CSV file (e.g.
            ``data/messy_rainfall.csv``).
        output_dir: Directory where output files are written.  Created
            automatically if it does not exist.

    Returns:
        The cleaned DataFrame with columns ``Date``, ``Region``, and
        ``Rainfall(mm)``.
    """
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    logger.info("Starting rainfall cleaning pipeline for '%s'.", input_path)

    df = load_raw(input_path)
    df = clean_text_columns(df)
    df = parse_dates(df, col="Date")
    df = normalize_numeric(df, col="Rainfall(mm)")
    df = deduplicate(df, subset=["Date_parsed", "Region"])

    save_cleaned(df, output_dir / "cleaned_rainfall.csv")
    save_summary(df, output_dir / "summary.txt")
    plot_rainfall(df, output_dir / "quick_plot.png")

    logger.info("Pipeline complete. %d row(s) in cleaned dataset.", len(df))
    return df
