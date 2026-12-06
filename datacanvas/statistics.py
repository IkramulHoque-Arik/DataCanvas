"""
statistics.py — Statistical calculations for numeric and categorical columns.

Uses Python's built-in statistics module for correctness,
with manual implementations where the stdlib falls short.
"""

import statistics as _stats
import math
from datacanvas.loader import DataSet
from datacanvas.inspector import classify_columns


# ── Helpers ──────────────────────────────────────────────────────────────────

def _numeric_values(dataset: DataSet, col: str) -> list[float]:
    """
    Extract non-missing numeric values from a column.
    Returns an empty list if none are parsable.
    """
    result = []
    for row in dataset.rows:
        raw = row.get(col, "")
        if raw == "":
            continue
        try:
            result.append(float(raw))
        except ValueError:
            pass
    return result


def _quartiles(data: list[float]) -> dict[str, float]:
    """
    Compute Q1, Q2 (median), Q3 using the standard interpolation method.
    """
    if not data:
        return {"q1": None, "q2": None, "q3": None}

    sorted_data = sorted(data)
    n = len(sorted_data)

    def _percentile(p):
        # Linear interpolation method (matches numpy default)
        pos = p / 100 * (n - 1)
        lower = int(pos)
        upper = lower + 1
        frac = pos - lower
        if upper >= n:
            return sorted_data[lower]
        return sorted_data[lower] + frac * (sorted_data[upper] - sorted_data[lower])

    return {
        "q1": round(_percentile(25), 4),
        "q2": round(_percentile(50), 4),
        "q3": round(_percentile(75), 4),
    }


# ── Numeric statistics ───────────────────────────────────────────────────────

def numeric_stats(dataset: DataSet, col: str) -> dict:
    """
    Full statistics for a single numeric column.
    """
    values = _numeric_values(dataset, col)
    total = len(dataset.rows)
    missing = total - len(values)

    if not values:
        return {"column": col, "error": "No numeric values found in this column."}

    q = _quartiles(values)
    iqr = round(q["q3"] - q["q1"], 4) if q["q1"] is not None else None

    try:
        mode_val = _stats.mode(values)
        mode_val = round(mode_val, 4)
    except _stats.StatisticsError:
        mode_val = None  # no unique mode

    std = round(_stats.stdev(values), 4) if len(values) > 1 else 0.0

    return {
        "column": col,
        "count": len(values),
        "missing": missing,
        "missing_pct": round(missing / total * 100, 2) if total else 0,
        "mean": round(_stats.mean(values), 4),
        "median": round(_stats.median(values), 4),
        "mode": mode_val,
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "range": round(max(values) - min(values), 4),
        "std": std,
        "variance": round(_stats.variance(values), 4) if len(values) > 1 else 0.0,
        "q1": q["q1"],
        "q2": q["q2"],
        "q3": q["q3"],
        "iqr": iqr,
        "sum": round(sum(values), 4),
    }


# ── Categorical statistics ───────────────────────────────────────────────────

def categorical_stats(dataset: DataSet, col: str) -> dict:
    """
    Frequency distribution for a categorical column.
    """
    values = [row.get(col, "") for row in dataset.rows]
    total = len(values)
    missing = sum(1 for v in values if v == "")

    freq: dict[str, int] = {}
    for v in values:
        if v == "":
            continue
        freq[v] = freq.get(v, 0) + 1

    # Sort by frequency descending
    sorted_freq = sorted(freq.items(), key=lambda x: x[1], reverse=True)

    return {
        "column": col,
        "total": total,
        "missing": missing,
        "missing_pct": round(missing / total * 100, 2) if total else 0,
        "unique_values": len(freq),
        "top_value": sorted_freq[0][0] if sorted_freq else None,
        "top_count": sorted_freq[0][1] if sorted_freq else None,
        "frequency": {k: v for k, v in sorted_freq},
        "frequency_pct": {
            k: round(v / (total - missing) * 100, 2)
            for k, v in sorted_freq
            if total - missing > 0
        },
    }


# ── Combined analysis ────────────────────────────────────────────────────────

def analyze_all(dataset: DataSet) -> dict:
    """
    Run statistics on all columns, returning numeric and categorical results.
    """
    col_types = classify_columns(dataset)
    numeric_results = []
    categorical_results = []

    for col, ctype in col_types.items():
        if ctype in ("numeric", "integer"):
            numeric_results.append(numeric_stats(dataset, col))
        elif ctype == "categorical":
            categorical_results.append(categorical_stats(dataset, col))

    return {
        "numeric": numeric_results,
        "categorical": categorical_results,
    }


# ── Pretty printer ───────────────────────────────────────────────────────────

def print_stats(results: dict):
    _header("DataCanvas — Statistical Analyzer")

    if results["numeric"]:
        _section("Numeric Columns")
        for s in results["numeric"]:
            if "error" in s:
                print(f"  {s['column']}: {s['error']}")
                continue
            print(f"\n  Column: {s['column']}")
            print(f"    Count    : {s['count']:>10,}  (missing: {s['missing']}, {s['missing_pct']}%)")
            print(f"    Mean     : {s['mean']:>14.4f}")
            print(f"    Median   : {s['median']:>14.4f}")
            print(f"    Mode     : {str(s['mode'] or 'N/A'):>14}")
            print(f"    Std Dev  : {s['std']:>14.4f}")
            print(f"    Min      : {s['min']:>14.4f}")
            print(f"    Max      : {s['max']:>14.4f}")
            print(f"    Range    : {s['range']:>14.4f}")
            print(f"    Q1 / Q3  : {s['q1']:>7.4f}  /  {s['q3']:.4f}")
            print(f"    IQR      : {s['iqr']:>14.4f}")

    if results["categorical"]:
        _section("Categorical Columns")
        for s in results["categorical"]:
            print(f"\n  Column: {s['column']}")
            print(f"    Unique values : {s['unique_values']}")
            print(f"    Missing       : {s['missing']} ({s['missing_pct']}%)")
            print(f"    Top value     : {s['top_value']} ({s['top_count']} occurrences)")
            print(f"    Frequency breakdown:")
            for val, count in list(s["frequency"].items())[:10]:
                pct = s["frequency_pct"].get(val, 0)
                bar = "█" * int(pct / 5)
                print(f"      {str(val):<20} {count:>5}  {pct:>6.1f}%  {bar}")
            if len(s["frequency"]) > 10:
                print(f"      ... and {len(s['frequency']) - 10} more values")

    print()


def _header(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def _section(title: str):
    print(f"\n  ── {title} {'─' * max(0, 44 - len(title))}")
