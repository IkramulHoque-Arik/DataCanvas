"""
quality.py — Data quality analysis.

Checks for missing values, duplicate rows, outliers (IQR method),
empty columns, and potentially invalid numeric values.

Important design notes:
  - An outlier is flagged for review, not automatically treated as an error.
  - Missing values are not filled with zero or any default.
  - A column of mixed numbers and text is flagged, not silently coerced.
"""

from datacanvas.loader import DataSet
from datacanvas.inspector import classify_columns, missing_value_report, duplicate_rows
from datacanvas.statistics import _numeric_values, _quartiles


# ── Outlier detection (IQR method) ───────────────────────────────────────────

def detect_outliers_iqr(dataset: DataSet, col: str) -> dict:
    """
    Detect outliers in a numeric column using the IQR fence method.

    Fence = Q1 - 1.5*IQR  to  Q3 + 1.5*IQR
    Values outside the fence are flagged as outliers.

    Note: An outlier is not necessarily an error — it may be a genuine
    extreme value that warrants investigation rather than removal.
    """
    values = _numeric_values(dataset, col)
    if len(values) < 4:
        return {
            "column": col,
            "outliers": [],
            "count": 0,
            "lower_fence": None,
            "upper_fence": None,
            "note": "Too few values to compute IQR reliably.",
        }

    q = _quartiles(values)
    q1, q3 = q["q1"], q["q3"]
    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outlier_values = [v for v in values if v < lower or v > upper]

    # Also collect which rows they come from
    outlier_rows = []
    for idx, row in enumerate(dataset.rows):
        raw = row.get(col, "")
        if raw == "":
            continue
        try:
            v = float(raw)
            if v < lower or v > upper:
                outlier_rows.append({"row": idx + 2, "value": v})  # +2 for 1-index + header
        except ValueError:
            pass

    return {
        "column": col,
        "outliers": outlier_values,
        "outlier_rows": outlier_rows,
        "count": len(outlier_values),
        "lower_fence": round(lower, 4),
        "upper_fence": round(upper, 4),
        "q1": q1,
        "q3": q3,
        "iqr": round(iqr, 4),
    }


# ── Mixed-type column detection ──────────────────────────────────────────────

def detect_mixed_type_columns(dataset: DataSet) -> list[dict]:
    """
    Find columns where some values parse as numbers and others do not.
    These are potentially invalid or inconsistently entered columns.
    """
    mixed = []
    for col in dataset.headers:
        values = [row.get(col, "") for row in dataset.rows if row.get(col, "") != ""]
        if not values:
            continue

        num_count = sum(1 for v in values if _is_numeric(v))
        str_count = len(values) - num_count
        ratio = num_count / len(values)

        # Flag as "mixed" if 10–90% parse as numeric (not purely one or the other)
        if 0.1 < ratio < 0.9:
            mixed.append(
                {
                    "column": col,
                    "numeric_values": num_count,
                    "text_values": str_count,
                    "total_non_missing": len(values),
                    "numeric_ratio": round(ratio, 3),
                }
            )
    return mixed


def _is_numeric(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


# ── Empty column detection ───────────────────────────────────────────────────

def detect_empty_columns(dataset: DataSet) -> list[str]:
    """Return column names where all values are missing."""
    empty = []
    for col in dataset.headers:
        all_missing = all(row.get(col, "") == "" for row in dataset.rows)
        if all_missing:
            empty.append(col)
    return empty


# ── Near-constant column detection ───────────────────────────────────────────

def detect_near_constant_columns(dataset: DataSet, threshold: float = 0.95) -> list[dict]:
    """
    Flag columns where one value dominates (>= threshold % of non-missing rows).
    Such columns carry very little information.
    """
    result = []
    for col in dataset.headers:
        values = [row.get(col, "") for row in dataset.rows if row.get(col, "") != ""]
        if not values:
            continue
        freq: dict[str, int] = {}
        for v in values:
            freq[v] = freq.get(v, 0) + 1
        top_val, top_count = max(freq.items(), key=lambda x: x[1])
        ratio = top_count / len(values)
        if ratio >= threshold:
            result.append(
                {
                    "column": col,
                    "dominant_value": top_val,
                    "ratio": round(ratio, 3),
                    "count": top_count,
                }
            )
    return result


# ── Full quality analysis ────────────────────────────────────────────────────

def analyze_quality(dataset: DataSet) -> dict:
    col_types = classify_columns(dataset)
    numeric_cols = [c for c, t in col_types.items() if t in ("numeric", "integer")]

    missing = missing_value_report(dataset)
    dupes = duplicate_rows(dataset)
    empty_cols = detect_empty_columns(dataset)
    mixed = detect_mixed_type_columns(dataset)
    near_const = detect_near_constant_columns(dataset)

    outlier_results = {col: detect_outliers_iqr(dataset, col) for col in numeric_cols}

    # Overall quality score (simple heuristic, 0–100)
    total = len(dataset.rows)
    total_cells = total * len(dataset.headers) if total else 1
    missing_cells = sum(info["count"] for info in missing.values())
    missing_ratio = missing_cells / total_cells if total_cells else 0
    dupe_ratio = len(dupes) / total if total else 0
    total_outliers = sum(r["count"] for r in outlier_results.values())
    outlier_ratio = total_outliers / total if total else 0

    score = max(
        0,
        round(
            100
            - missing_ratio * 40
            - dupe_ratio * 30
            - outlier_ratio * 10
            - len(empty_cols) * 5
            - len(mixed) * 5
        ),
    )

    return {
        "row_count": total,
        "col_count": len(dataset.headers),
        "missing": missing,
        "total_missing_cells": missing_cells,
        "missing_pct": round(missing_ratio * 100, 2),
        "duplicates": dupes,
        "duplicate_count": len(dupes),
        "empty_columns": empty_cols,
        "mixed_type_columns": mixed,
        "near_constant_columns": near_const,
        "outliers": outlier_results,
        "quality_score": score,
    }


# ── Pretty printer ───────────────────────────────────────────────────────────

def print_quality(result: dict):
    _header("DataCanvas — Data Quality Analyzer")

    score = result["quality_score"]
    grade = "Excellent" if score >= 90 else "Good" if score >= 75 else "Fair" if score >= 55 else "Poor"
    bar = "█" * (score // 5) + "░" * (20 - score // 5)
    print(f"\n  Quality Score: {score}/100  [{bar}]  {grade}")

    _section("Missing Values")
    any_missing = any(v["count"] > 0 for v in result["missing"].values())
    if any_missing:
        print(f"  Total missing cells: {result['total_missing_cells']} ({result['missing_pct']}% of all data)")
        print(f"\n  {'Column':<30} {'Missing':>8}  {'%':>7}")
        print(f"  {'-'*30} {'-'*8}  {'-'*7}")
        for col, info in result["missing"].items():
            if info["count"] > 0:
                bar_len = int(info["percent"] / 5)
                bar = "▓" * bar_len
                print(f"  {col:<30} {info['count']:>8}  {info['percent']:>6.1f}%  {bar}")
    else:
        print("  ✓  No missing values found.")

    _section("Duplicate Rows")
    if result["duplicate_count"]:
        rows_shown = result["duplicates"][:10]
        print(f"  ⚠  {result['duplicate_count']} duplicate row(s) detected.")
        print(f"     Row numbers (CSV line): {[r + 2 for r in rows_shown]}", end="")
        if result["duplicate_count"] > 10:
            print(f" ... and {result['duplicate_count'] - 10} more")
        else:
            print()
    else:
        print("  ✓  No duplicate rows found.")

    _section("Empty Columns")
    if result["empty_columns"]:
        print(f"  ⚠  {len(result['empty_columns'])} column(s) are entirely empty:")
        for c in result["empty_columns"]:
            print(f"       • {c}")
    else:
        print("  ✓  No empty columns found.")

    _section("Outlier Detection (IQR Method)")
    print("  Note: Outliers are flagged for review — they are not automatically errors.")
    any_outliers = False
    for col, r in result["outliers"].items():
        if r["count"] > 0:
            any_outliers = True
            print(f"\n  {col}: {r['count']} outlier(s)")
            print(f"    IQR fence: [{r['lower_fence']}, {r['upper_fence']}]")
            vals = [str(round(v, 2)) for v in r["outliers"][:6]]
            if r["count"] > 6:
                vals.append("...")
            print(f"    Values   : {', '.join(vals)}")
    if not any_outliers:
        print("  ✓  No outliers detected in any numeric column.")

    if result["mixed_type_columns"]:
        _section("Mixed-Type Columns (Potential Data Entry Issues)")
        for m in result["mixed_type_columns"]:
            print(
                f"  ⚠  {m['column']}: {m['numeric_values']} numeric / "
                f"{m['text_values']} text values in the same column"
            )

    print()


def _header(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def _section(title: str):
    print(f"\n  ── {title} {'─' * max(0, 44 - len(title))}")
