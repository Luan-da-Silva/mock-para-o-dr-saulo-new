# rainfall_cleaner

A production-ready Python package for cleaning messy rainfall CSV data.

Converts a raw, noisy CSV (mixed date formats, comma decimals, duplicates,
junk rows) into a clean, analysis-ready dataset with a single function call.

---

## Installation

```bash
pip install -e .
```

For development (includes `pytest`):

```bash
pip install -e ".[dev]"
```

Requires Python ≥ 3.9.

---

## Quick Start

```python
from pathlib import Path
from rainfall_cleaner import clean_rainfall

cleaned = clean_rainfall(
    input_path=Path("data/messy_rainfall.csv"),
    output_dir=Path("output"),
)
print(cleaned)
```

The pipeline writes three files to `output_dir`:

| File | Description |
|------|-------------|
| `cleaned_rainfall.csv` | Tidy, deduplicated CSV |
| `summary.txt` | Descriptive statistics (`DataFrame.describe`) |
| `quick_plot.png` | Rainfall line plot by region |

---

## API Reference

### `rainfall_cleaner.clean_rainfall(input_path, output_dir) → DataFrame`

Full pipeline: **load → clean → save**.

| Parameter | Type | Description |
|-----------|------|-------------|
| `input_path` | `pathlib.Path` | Path to the raw CSV file |
| `output_dir` | `pathlib.Path` | Directory for output files (created if absent) |

**Returns** the cleaned `pd.DataFrame` with columns `Date`, `Region`, `Rainfall(mm)`.

---

### `rainfall_cleaner.cleaning` module

| Function | Description |
|----------|-------------|
| `clean_text_columns(df)` | Strip whitespace; title-case `Region` |
| `parse_dates(df, col="Date")` | Parse dates with `errors="coerce"`; drop invalid rows |
| `normalize_numeric(df, col="Rainfall(mm)")` | Comma→dot, NaN→median imputation |
| `deduplicate(df, subset=None)` | Remove duplicate rows; select and rename columns |

### `rainfall_cleaner.io` module

| Function | Description |
|----------|-------------|
| `load_raw(path)` | Load a raw CSV into a DataFrame |
| `save_cleaned(df, path)` | Write cleaned DataFrame to CSV |
| `save_summary(df, path)` | Write `describe()` output to a text file |

### `rainfall_cleaner.plotting` module

| Function | Description |
|----------|-------------|
| `plot_rainfall(df, output_path)` | Save a rainfall-over-time line plot (PNG, 160 dpi) |

---

## Running Tests

```bash
python -m pytest tests/ -v
```
