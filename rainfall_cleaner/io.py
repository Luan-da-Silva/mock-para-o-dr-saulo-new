"""I/O helpers for the rainfall_cleaner pipeline.

Provides functions to load raw CSV data and persist the cleaned DataFrame and
a plain-text summary to disk.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def load_raw(path: Path) -> pd.DataFrame:
    """Load a raw rainfall CSV file into a DataFrame.

    Args:
        path: Absolute or relative path to the CSV file to load.

    Returns:
        A DataFrame containing the raw, uncleaned data exactly as read by
        ``pandas.read_csv``.

    Raises:
        FileNotFoundError: If *path* does not point to an existing file.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Raw data file not found: {path}")

    df = pd.read_csv(path)
    logger.info("Loaded %d row(s) from '%s'.", len(df), path)
    return df


def save_cleaned(df: pd.DataFrame, path: Path) -> None:
    """Write a cleaned DataFrame to a CSV file.

    The parent directory is created automatically if it does not already exist.

    Args:
        df: The cleaned DataFrame to persist.
        path: Destination file path (e.g. ``output/cleaned_rainfall.csv``).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    logger.info("Saved cleaned data (%d row(s)) to '%s'.", len(df), path)


def save_summary(df: pd.DataFrame, path: Path) -> None:
    """Write a plain-text descriptive-statistics summary of a DataFrame to disk.

    The summary is produced by ``DataFrame.describe(include="all")`` and
    written as a UTF-8 text file.  The parent directory is created
    automatically if it does not already exist.

    Args:
        df: The DataFrame whose statistics are to be summarised.
        path: Destination file path (e.g. ``output/summary.txt``).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    summary_text = df.describe(include="all").to_string()
    path.write_text(summary_text, encoding="utf-8")
    logger.info("Saved summary to '%s'.", path)
