"""
inspector.py — Dataset structure inspection.

Identifies column types, missing values, duplicates,
and gives a structural overview of the dataset.
"""

from datacanvas.loader import DataSet


# ── Type classification ──────────────────────────────────────────────────────

def _try_float(value: str) -> bool:
    """Return True if the string can be parsed as a float."""
    if value == "":
        return False
    try:
        float(value)
        return True
    except ValueError:
        return False


def _try_int(value: str) -> bool:
    if value == "":
        return False
    try:
        int(value)
        return True
    except ValueError:
        return False


def classify_columns(dataset: DataSet) -> dict[str, str]:
    """
    Classify each column as 'numeric', 'integer', or 'categorical'.

    A column is numeric if ≥80 % of its non-missing values parse as float.
    A numeric column is 'integer' if all those values are whole numbers.
    Everything else is 'categorical'.
    """
    types = {}
    for col in dataset.headers:
        values = [row[col] for row in dataset.rows if row.get(col, "") != ""]
        if not values:
            types[col] = "empty"
            continue

        numeric_count = sum(1 for v in values if _try_float(v))
        ratio = numeric_count / len(values)

        if ratio >= 0.8:
            int_count = sum(
                1 for v in values if _try_float(v) and float(v) == int(float(v))
            )
            if int_count == numeric_count:
                types[col] = "integer"
            else:
                types[col] = "numeric"
        else:
            types[col] = "categorical"

    return types


# ── Missing and duplicate detection ─────────────────────────────────────────

def missing_value_report(dataset: DataSet) -> dict[str, dict]:
    """
    For each column, count missing (empty string) values.

    Returns a dict: {col: {"count": int, "percent": float}}
    """
    total = len(dataset.rows)
    report = {}
    for col in dataset.headers:
        missing = sum(1 for row in dataset.rows if row.get(col, "") == "")
        report[col] = {
            "count": missing,
            "percent": round((missing / total * 100) if total else 0, 2),
        }
    return report


def duplicate_rows(dataset: DataSet) -> list[int]:
    """
    Return 0-based indices of rows that are exact duplicates
    of an earlier row (all column values identical).
    """
    seen = set()
    dupes = []
    for idx, row in enumerate(dataset.rows):
        # Build a hashable key from all column values in header order
        key = tuple(row.get(col, "") for col in dataset.headers)
        if key in seen:
            dupes.append(idx)
        else:
            seen.add(key)
    return dupes


def sample_rows(dataset: DataSet, n: int = 5) -> list[dict]:
    """Return up to n rows from the dataset."""
    return dataset.rows[:n]


# ── Main inspection function ─────────────────────────────────────────────────

def inspect(dataset: DataSet) -> dict:
    """
    Full structural inspection of the dataset.

    Returns a comprehensive inspection result dict.
    """
    col_types = classify_columns(dataset)
    missing = missing_value_report(dataset)
    dupes = duplicate_rows(dataset)

    numeric_cols = [c for c, t in col_types.items() if t in ("numeric", "integer")]
    categorical_cols = [c for c, t in col_types.items() if t == "categorical"]
    empty_cols = [c for c, t in col_types.items() if t == "empty"]

    cols_with_missing = {
        col: info for col, info in missing.items() if info["count"] > 0
    }

    return {
        "filename": dataset.filename,
        "filepath": dataset.filepath,
        "row_count": len(dataset.rows),
        "col_count": len(dataset.headers),
        "headers": dataset.headers,
        "column_types": col_types,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "empty_columns": empty_cols,
        "missing_values": missing,
        "cols_with_missing": cols_with_missing,
        "duplicate_indices": dupes,
        "duplicate_count": len(dupes),
        "sample_rows": sample_rows(dataset),
    }


# ── Pretty printer ───────────────────────────────────────────────────────────

def print_inspection(result: dict):
    """Print the inspection results to the terminal."""
    _header("DataCanvas — Dataset Inspector")
    print(f"  File   : {result['filepath']}")
    print(f"  Rows   : {result['row_count']:,}")
    print(f"  Columns: {result['col_count']}")

    _section("Column Overview")
    type_width = max(len(t) for t in result["column_types"].values())
    print(f"  {'Column':<30} {'Type':<{type_width + 2}} {'Missing':>8}")
    print(f"  {'-'*30} {'-'*(type_width+2)} {'-'*8}")
    for col in result["headers"]:
        ctype = result["column_types"].get(col, "?")
        miss = result["missing_values"].get(col, {})
        miss_pct = f"{miss.get('percent', 0):.1f}%"
        flag = " ⚠" if miss.get("count", 0) > 0 else ""
        print(f"  {col:<30} {ctype:<{type_width + 2}} {miss_pct:>8}{flag}")

    if result["duplicate_count"]:
        _section("Duplicates")
        print(f"  ⚠  {result['duplicate_count']} duplicate row(s) detected.")
    else:
        _section("Duplicates")
        print("  ✓  No duplicate rows found.")

    _section("Sample Records (first 5 rows)")
    if result["sample_rows"]:
        cols = result["headers"][:6]  # limit columns for readability
        col_w = 16
        header_line = "  " + "  ".join(c[:col_w - 1].ljust(col_w) for c in cols)
        print(header_line)
        print("  " + "  ".join("-" * col_w for _ in cols))
        for row in result["sample_rows"]:
            line = "  " + "  ".join(
                str(row.get(c, ""))[:col_w - 1].ljust(col_w) for c in cols
            )
            print(line)
        if len(result["headers"]) > 6:
            print(f"  ... and {len(result['headers']) - 6} more column(s)")

    print()


def _header(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def _section(title: str):
    print(f"\n  ── {title} {'─' * max(0, 44 - len(title))}")
