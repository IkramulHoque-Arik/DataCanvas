# DataCanvas

**A Python command-line data analysis and visualization toolkit.**

Turn raw CSV datasets into statistical insights, professional graphs, and downloadable PDF reports — with a single command.

---

## Setup

```bash
# 1. Clone or download the project
cd datacanvas

# 2. Install dependencies
pip install -r requirements.txt

# 3. Verify it works
python project.py inspect samples/students.csv
```

**Requirements:** Python 3.10 or later.

---

## Commands

### Inspect — Understand your dataset's structure

```bash
python project.py inspect students.csv
```

Outputs:
- Row and column count
- Column names and detected types (numeric / integer / categorical / empty)
- Missing value counts per column
- Duplicate row count
- Sample records (first 5 rows)

---

### Stats — Calculate statistical summaries

```bash
python project.py stats students.csv
```

**Numeric columns:**
mean, median, mode, standard deviation, min, max, range, Q1, Q3, IQR

**Categorical columns:**
unique value count, top value, frequency breakdown with percentages

---

### Graph — Generate a specific chart

```bash
# Histogram (distribution of a numeric column)
python project.py graph students.csv --type histogram --column Age

# Bar chart (sum of Y per category in X)
python project.py graph students.csv --type bar --x Department --y GPA

# Line chart
python project.py graph sales.csv --type line --x Month --y Revenue

# Scatter plot (optionally color-coded by a third column)
python project.py graph students.csv --type scatter --x GPA --y Score --color Department

# Pie chart (category distribution)
python project.py graph students.csv --type pie --column Department

# Box plot (optionally grouped)
python project.py graph students.csv --type box --column GPA --group Department

# Correlation heatmap (all numeric columns)
python project.py graph students.csv --type heatmap

# Save to a custom directory
python project.py graph students.csv --type histogram --column Age --output charts/
```

Supported chart types: `histogram`, `bar`, `line`, `scatter`, `pie`, `box`, `heatmap`

Each chart is saved as both **PNG** (for reports and sharing) and **SVG** (for editing in Inkscape or Illustrator).

---

### Quality — Analyze data quality

```bash
python project.py quality students.csv
```

Outputs:
- Overall quality score (0–100)
- Missing value breakdown per column
- Duplicate row count
- Outlier detection (IQR method) with fence values
- Mixed-type columns (potential data entry errors)
- Empty columns

> **Note:** An outlier is flagged for review, not automatically deleted. A missing value is never silently replaced with zero.

---

### Report — Generate a complete PDF report

```bash
python project.py report students.csv --output results/
```

Creates a folder containing:
- `report_students.pdf` — multi-page PDF with dataset overview, statistics, quality findings, and all charts
- `charts/` — PNG and SVG chart files

---

### Visualize — Generate all charts at once

```bash
python project.py visualize students.csv --all
python project.py visualize students.csv --all --output charts/
```

Automatically generates a sensible set of charts:
- Histograms for numeric columns
- Bar chart (first categorical × first numeric)
- Scatter plot (first two numeric columns, color by category)
- Box plots per numeric column
- Pie charts for categorical columns
- Correlation heatmap

---

## Project Structure

```
datacanvas/
├── project.py              CLI entry point
├── requirements.txt
├── README.md
│
├── datacanvas/
│   ├── __init__.py
│   ├── loader.py           CSV loading and validation
│   ├── inspector.py        Dataset inspection (types, missing, duplicates)
│   ├── statistics.py       Statistical calculations
│   ├── quality.py          Data quality analysis (outliers, etc.)
│   ├── visualizer.py       Graph generation (Matplotlib)
│   └── report.py           PDF report generation (ReportLab)
│
├── tests/
│   └── test_project.py     Automated unit tests
│
└── samples/
    ├── students.csv
    └── sales.csv
```

---

## Running Tests

```bash
python -m pytest tests/ -v
# or without pytest:
python -m unittest tests/test_project.py -v
```

---

## Design Principles

1. **Statistically honest.** Outliers are flagged, not silently removed. Missing values are never filled with zero. Categorical columns are never coerced to numbers.

2. **Core logic uses Python stdlib.** `csv` and `statistics` modules handle the data processing. Matplotlib and ReportLab are used only for output — not for computation.

3. **Modular.** Each module has a single responsibility. You can import and use `datacanvas.statistics` or `datacanvas.visualizer` independently from your own scripts.

4. **CLI-first.** `argparse` powers the CLI. No interactive prompts, no GUIs, no web servers.

---

## Example Output

```
============================================================
  DataCanvas — Dataset Inspector
============================================================

  File   : students.csv
  Rows   : 52
  Columns: 8

  ── Column Overview ──────────────────────────────────────
  Column                         Type        Missing
  ------------------------------ ----------- --------
  Name                           categorical     1.9%  ⚠
  Age                            integer         0.0%
  Gender                         categorical     0.0%
  Department                     categorical     0.0%
  GPA                            numeric         0.0%
  Attendance                     integer         1.9%  ⚠
  Score                          integer         0.0%
  City                           categorical     1.9%  ⚠

  ── Duplicates ───────────────────────────────────────────
  ✓  No duplicate rows found.
```

---

## Limitations

- Reads CSV files only (not Excel, JSON, or databases).
- No machine learning or predictive analytics.
- No interactive dashboard or web interface.
- For very large files (>100,000 rows), graph generation may be slow.

---

## License

MIT License. Free to use, modify, and distribute.
