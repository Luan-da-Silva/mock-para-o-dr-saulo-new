"""Tests for rainfall_cleaner.cleaning module."""

from __future__ import annotations

import pandas as pd
import pytest

from rainfall_cleaner.cleaning import (
    clean_text_columns,
    deduplicate,
    normalize_numeric,
    parse_dates,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def raw_df() -> pd.DataFrame:
    """A small DataFrame that mirrors the messy notebook sample data."""
    return pd.DataFrame(
        {
            "Date": [
                "2024-01-01",
                "01/02/2024",
                "2024/01/03",
                "",
                "2024-01-05",
                "junk_row",
                "2024-01-05",
            ],
            "Rainfall(mm)": [
                " 12.5 ",
                "NaN",
                "15.0",
                "",
                "20,3",
                "junk_value",
                "20,3",
            ],
            "Region": ["North", "south", "EAST", "West", "north", "??", "north"],
            "Note": ["ok", "error", "ok", "missing", "ok", "not needed", "ok"],
        }
    )


# ---------------------------------------------------------------------------
# clean_text_columns
# ---------------------------------------------------------------------------


class TestCleanTextColumns:
    def test_strips_whitespace(self) -> None:
        df = pd.DataFrame({"Region": ["  North ", " south"], "Val": [" 1.0 ", "2.0"]})
        result = clean_text_columns(df)
        assert result["Region"].tolist() == ["North", "South"]
        assert result["Val"].tolist() == ["1.0", "2.0"]

    def test_title_case_region(self) -> None:
        df = pd.DataFrame({"Region": ["north", "SOUTH", "East"]})
        result = clean_text_columns(df)
        assert result["Region"].tolist() == ["North", "South", "East"]

    def test_no_region_column(self) -> None:
        """Function should not raise when Region column is absent."""
        df = pd.DataFrame({"Val": [" foo ", " bar "]})
        result = clean_text_columns(df)
        assert result["Val"].tolist() == ["foo", "bar"]

    def test_does_not_mutate_original(self, raw_df: pd.DataFrame) -> None:
        original_copy = raw_df.copy()
        clean_text_columns(raw_df)
        pd.testing.assert_frame_equal(raw_df, original_copy)


# ---------------------------------------------------------------------------
# parse_dates
# ---------------------------------------------------------------------------


class TestParseDates:
    def test_valid_dates_kept(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "2024-01-05"]})
        result = parse_dates(df, col="Date")
        assert len(result) == 2
        assert result["Date_parsed"].notna().all()

    def test_invalid_dates_dropped(self) -> None:
        df = pd.DataFrame(
            {"Date": ["2024-01-01", "", "junk_row", "nan", "2024-01-05"]}
        )
        result = parse_dates(df, col="Date")
        # Only the two valid ISO dates survive
        assert len(result) == 2

    def test_date_parsed_column_added(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01"]})
        result = parse_dates(df, col="Date")
        assert "Date_parsed" in result.columns

    def test_missing_column_raises(self) -> None:
        df = pd.DataFrame({"Other": ["2024-01-01"]})
        with pytest.raises(KeyError, match="Date"):
            parse_dates(df, col="Date")

    def test_does_not_mutate_original(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "bad"]})
        original_len = len(df)
        parse_dates(df, col="Date")
        assert len(df) == original_len


# ---------------------------------------------------------------------------
# normalize_numeric
# ---------------------------------------------------------------------------


class TestNormalizeNumeric:
    def test_comma_decimal_converted(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["20,3"]})
        result = normalize_numeric(df, col="Rainfall(mm)")
        assert result["Rainfall(mm)_norm"].iloc[0] == pytest.approx(20.3)

    def test_space_stripped(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": [" 12.5 "]})
        result = normalize_numeric(df, col="Rainfall(mm)")
        assert result["Rainfall(mm)_norm"].iloc[0] == pytest.approx(12.5)

    def test_nan_filled_with_median(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["10.0", "nan", "20.0"]})
        result = normalize_numeric(df, col="Rainfall(mm)")
        # median of [10.0, 20.0] is 15.0
        assert result["Rainfall(mm)_norm"].iloc[1] == pytest.approx(15.0)

    def test_non_numeric_string_becomes_median(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["10.0", "junk", "30.0"]})
        result = normalize_numeric(df, col="Rainfall(mm)")
        assert result["Rainfall(mm)_norm"].iloc[1] == pytest.approx(20.0)

    def test_norm_column_created(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["5.0"]})
        result = normalize_numeric(df, col="Rainfall(mm)")
        assert "Rainfall(mm)_norm" in result.columns

    def test_missing_column_raises(self) -> None:
        df = pd.DataFrame({"Other": ["5.0"]})
        with pytest.raises(KeyError, match="Other_col"):
            normalize_numeric(df, col="Other_col")

    def test_does_not_mutate_original(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["10.0", "20.0"]})
        original_cols = list(df.columns)
        normalize_numeric(df, col="Rainfall(mm)")
        assert list(df.columns) == original_cols


# ---------------------------------------------------------------------------
# deduplicate
# ---------------------------------------------------------------------------


class TestDeduplicate:
    def _make_cleaned_df(self) -> pd.DataFrame:
        """Return a DataFrame shaped as it would be after parse_dates + normalize_numeric."""
        return pd.DataFrame(
            {
                "Date": ["2024-01-01", "2024-01-05", "2024-01-05"],
                "Date_parsed": pd.to_datetime(
                    ["2024-01-01", "2024-01-05", "2024-01-05"]
                ),
                "Region": ["North", "North", "North"],
                "Rainfall(mm)": [" 12.5 ", "20,3", "20,3"],
                "Rainfall(mm)_norm": [12.5, 20.3, 20.3],
                "Note": ["ok", "ok", "ok"],
            }
        )

    def test_duplicates_removed(self) -> None:
        df = self._make_cleaned_df()
        result = deduplicate(df)
        assert len(result) == 2

    def test_output_columns(self) -> None:
        df = self._make_cleaned_df()
        result = deduplicate(df)
        assert list(result.columns) == ["Date", "Region", "Rainfall(mm)"]

    def test_sorted_by_date_region(self) -> None:
        df = pd.DataFrame(
            {
                "Date_parsed": pd.to_datetime(["2024-01-05", "2024-01-01"]),
                "Region": ["North", "South"],
                "Rainfall(mm)_norm": [20.3, 12.5],
            }
        )
        result = deduplicate(df, subset=["Date_parsed", "Region"])
        assert result["Date"].iloc[0] == pd.Timestamp("2024-01-01")

    def test_custom_subset(self) -> None:
        df = pd.DataFrame(
            {
                "Date_parsed": pd.to_datetime(["2024-01-01", "2024-01-01"]),
                "Region": ["North", "North"],
                "Rainfall(mm)_norm": [10.0, 20.0],
            }
        )
        result = deduplicate(df, subset=["Date_parsed"])
        assert len(result) == 1
