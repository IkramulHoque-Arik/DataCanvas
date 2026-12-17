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

---

## Limitations

- Reads CSV files only (not Excel, JSON, or databases).
- No machine learning or predictive analytics.
- No interactive dashboard or web interface.
- For very large files (>100,000 rows), graph generation may be slow.

---

## License

MIT License. Free to use, modify, and distribute.
