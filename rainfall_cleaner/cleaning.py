"""Core cleaning functions for the rainfall_cleaner pipeline.

This module provides individual, composable cleaning steps for messy rainfall
CSV data: text normalisation, date parsing, numeric normalisation, and
deduplication.
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace from all object columns and title-case the Region column.

    Args:
        df: Input DataFrame containing raw, potentially messy text data.

    Returns:
        A new DataFrame with whitespace stripped from every string column and
        the ``Region`` column (if present) converted to title-case.
    """
    df = df.copy()
    obj_cols = df.select_dtypes(include="object").columns
    for col in obj_cols:
        df[col] = df[col].astype(str).str.strip()
        logger.debug("Stripped whitespace from column '%s'.", col)

    if "Region" in df.columns:
        df["Region"] = df["Region"].str.title()
        logger.debug("Title-cased Region column.")

    return df


def parse_dates(df: pd.DataFrame, col: str = "Date") -> pd.DataFrame:
    """Parse a date column with mixed formats; drop rows whose date is invalid.

    Unparseable values (empty strings, ``"nan"``, junk text) are coerced to
    ``NaT`` and the corresponding rows are removed from the DataFrame.

    Args:
        df: Input DataFrame containing the date column to parse.
        col: Name of the column holding raw date strings. Defaults to
            ``"Date"``.

    Returns:
        A new DataFrame with an added ``Date_parsed`` column (``datetime64``)
        and all rows with invalid dates removed.

    Raises:
        KeyError: If *col* is not present in *df*.
    """
    if col not in df.columns:
        raise KeyError(f"Column '{col}' not found in DataFrame.")

    df = df.copy()
    df["Date_parsed"] = pd.to_datetime(df[col], errors="coerce")
    before = len(df)
    df = df[df["Date_parsed"].notna()].copy()
    after = len(df)
    dropped = before - after
    if dropped:
        logger.info("Dropped %d row(s) with invalid dates in column '%s'.", dropped, col)
    return df


def normalize_numeric(df: pd.DataFrame, col: str = "Rainfall(mm)") -> pd.DataFrame:
    """Normalise a numeric column that may contain comma decimals or spaces.

    Steps applied in order:

    1. Replace commas with dots (European decimal separator).
    2. Strip all remaining whitespace.
    3. Coerce to ``float``; non-numeric strings become ``NaN``.
    4. Fill remaining ``NaN`` values with the column **median**.

    The normalised values are written to a new column named ``<col>_norm``
    (e.g. ``Rainfall(mm)_norm``).

    Args:
        df: Input DataFrame containing the column to normalise.
        col: Name of the column to process. Defaults to ``"Rainfall(mm)"``.

    Returns:
        A new DataFrame with an added ``<col>_norm`` column containing clean
        ``float`` values.

    Raises:
        KeyError: If *col* is not present in *df*.
    """
    if col not in df.columns:
        raise KeyError(f"Column '{col}' not found in DataFrame.")

    df = df.copy()
    norm_col = f"{col}_norm"
    df[norm_col] = (
        df[col]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .str.replace(" ", "", regex=False)
    )
    df[norm_col] = pd.to_numeric(df[norm_col], errors="coerce")
    median_val = df[norm_col].median(skipna=True)
    filled = df[norm_col].isna().sum()
    df[norm_col] = df[norm_col].fillna(median_val)
    if filled:
        logger.info(
            "Filled %d NaN value(s) in '%s' with median %.4f.", filled, norm_col, median_val
        )
    logger.debug("Normalised numeric column '%s' -> '%s'.", col, norm_col)
    return df


def deduplicate(df: pd.DataFrame, subset: list[str] | None = None) -> pd.DataFrame:
    """Remove duplicate rows, then select and rename columns for the final output.

    After deduplication the function selects ``Date_parsed``, ``Region``, and
    ``Rainfall(mm)_norm``, renames them to ``Date``, ``Region``, and
    ``Rainfall(mm)`` respectively, sorts by date and region, and resets the
    index.

    Args:
        df: Input DataFrame that must contain ``Date_parsed``,
            ``Region``, and ``Rainfall(mm)_norm`` columns.
        subset: Columns to use as the deduplication key.  Defaults to
            ``["Date_parsed", "Region"]``.

    Returns:
        A tidy DataFrame with columns ``Date``, ``Region``, ``Rainfall(mm)``
        sorted by ``Date`` then ``Region``.
    """
    if subset is None:
        subset = ["Date_parsed", "Region"]

    before = len(df)
    df = df.drop_duplicates(subset=subset)
    after = len(df)
    dropped = before - after
    if dropped:
        logger.info("Removed %d duplicate row(s) on subset %s.", dropped, subset)

    clean = df.loc[:, ["Date_parsed", "Region", "Rainfall(mm)_norm"]].rename(
        columns={"Date_parsed": "Date", "Rainfall(mm)_norm": "Rainfall(mm)"}
    )
    clean = clean.sort_values(["Date", "Region"]).reset_index(drop=True)
    return clean
