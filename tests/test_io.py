"""Tests for rainfall_cleaner.io module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from rainfall_cleaner.io import load_raw, save_cleaned, save_summary


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_df() -> pd.DataFrame:
    """A small, already-cleaned DataFrame for I/O tests."""
    return pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-01-01", "2024-01-05"]),
            "Region": ["North", "North"],
            "Rainfall(mm)": [12.5, 20.3],
        }
    )


# ---------------------------------------------------------------------------
# load_raw
# ---------------------------------------------------------------------------


class TestLoadRaw:
    def test_loads_csv(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "raw.csv"
        csv_file.write_text("Date,Rainfall(mm),Region\n2024-01-01,12.5,North\n")
        df = load_raw(csv_file)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert list(df.columns) == ["Date", "Rainfall(mm)", "Region"]

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_raw(tmp_path / "nonexistent.csv")

    def test_returns_dataframe(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("A,B\n1,2\n3,4\n")
        result = load_raw(csv_file)
        assert isinstance(result, pd.DataFrame)
        assert result.shape == (2, 2)


# ---------------------------------------------------------------------------
# save_cleaned
# ---------------------------------------------------------------------------


class TestSaveCleaned:
    def test_file_written(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "output" / "cleaned.csv"
        save_cleaned(sample_df, out)
        assert out.exists()

    def test_content_correct(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "cleaned.csv"
        save_cleaned(sample_df, out)
        loaded = pd.read_csv(out)
        assert len(loaded) == len(sample_df)
        assert list(loaded.columns) == list(sample_df.columns)

    def test_creates_parent_dirs(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "deep" / "nested" / "dir" / "cleaned.csv"
        save_cleaned(sample_df, out)
        assert out.exists()


# ---------------------------------------------------------------------------
# save_summary
# ---------------------------------------------------------------------------


class TestSaveSummary:
    def test_file_written(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "summary.txt"
        save_summary(sample_df, out)
        assert out.exists()

    def test_content_is_text(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "summary.txt"
        save_summary(sample_df, out)
        content = out.read_text(encoding="utf-8")
        assert len(content) > 0

    def test_creates_parent_dirs(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        out = tmp_path / "reports" / "summary.txt"
        save_summary(sample_df, out)
        assert out.exists()


# ---------------------------------------------------------------------------
# Integration: clean_rainfall pipeline
# ---------------------------------------------------------------------------


class TestCleanRainfallIntegration:
    """Integration test for the full pipeline via the public API."""

    def test_full_pipeline(self, tmp_path: Path) -> None:
        from rainfall_cleaner import clean_rainfall

        # Write a small messy CSV (mirrors the notebook sample data)
        raw_csv = tmp_path / "messy_rainfall.csv"
        raw_csv.write_text(
            "Date,Rainfall(mm),Region,Note\n"
            "2024-01-01, 12.5 ,North,ok\n"
            "01/02/2024,NaN,south,error\n"
            "2024/01/03,15.0,EAST,ok\n"
            ",,,missing\n"
            "2024-01-05,20\\,3,north,ok\n"
            "junk_row,junk_value,??,not needed\n"
            "2024-01-05,20.3,north,ok\n",
            encoding="utf-8",
        )
        # Replace the escaped comma with a real comma for the last duplicate
        raw_csv.write_text(
            "Date,Rainfall(mm),Region,Note\n"
            "2024-01-01, 12.5 ,North,ok\n"
            "2024-01-05,20.3,north,ok\n"
            "2024-01-05,20.3,north,ok\n",  # duplicate
            encoding="utf-8",
        )

        output_dir = tmp_path / "output"
        cleaned = clean_rainfall(raw_csv, output_dir)

        # Structural checks
        assert isinstance(cleaned, pd.DataFrame)
        assert list(cleaned.columns) == ["Date", "Region", "Rainfall(mm)"]
        # Duplicate removed → 2 rows become 1
        assert len(cleaned) == 2

        # Output files created
        assert (output_dir / "cleaned_rainfall.csv").exists()
        assert (output_dir / "summary.txt").exists()
        assert (output_dir / "quick_plot.png").exists()
