"""
test_project.py — Automated tests for DataCanvas.

Tests cover:
  - CSV loading and validation
  - Dataset inspection
  - Statistical calculations
  - Data quality checks
  - Edge cases: empty files, missing values, duplicates
"""

import os
import sys
import csv
import tempfile
import unittest

# Make sure the project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datacanvas.loader import load_csv, DataSet
from datacanvas.inspector import (
    classify_columns, missing_value_report, duplicate_rows, inspect
)
from datacanvas.statistics import (
    _numeric_values, _quartiles, numeric_stats, categorical_stats, analyze_all
)
from datacanvas.quality import (
    detect_outliers_iqr, detect_empty_columns, detect_mixed_type_columns,
    analyze_quality
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_csv(rows: list[list], headers: list[str] = None) -> str:
    """Write a temporary CSV and return its file path."""
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="") as f:
        writer = csv.writer(f)
        if headers:
            writer.writerow(headers)
        writer.writerows(rows)
    return path


# ── Loader tests ─────────────────────────────────────────────────────────────

class TestLoader(unittest.TestCase):

    def test_load_valid_csv(self):
        path = _make_csv(
            [["Alice", 20], ["Bob", 22]],
            headers=["Name", "Age"]
        )
        ds = load_csv(path)
        self.assertIsInstance(ds, DataSet)
        self.assertEqual(len(ds), 2)
        self.assertEqual(ds.headers, ["Name", "Age"])
        os.unlink(path)

    def test_load_missing_values(self):
        path = _make_csv(
            [["Alice", "20"], ["Bob", ""], ["", "25"]],
            headers=["Name", "Age"]
        )
        ds = load_csv(path)
        self.assertEqual(len(ds), 3)
        self.assertEqual(ds.rows[1]["Age"], "")
        os.unlink(path)

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            load_csv("/nonexistent/path/file.csv")

    def test_empty_file(self):
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        with self.assertRaises(ValueError):
            load_csv(path)
        os.unlink(path)

    def test_unsupported_extension(self):
        fd, path = tempfile.mkstemp(suffix=".xlsx")
        os.close(fd)
        with self.assertRaises(ValueError):
            load_csv(path)
        os.unlink(path)

    def test_whitespace_stripped(self):
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "w") as f:
            f.write(" Name , Age \n Alice , 20 \n")
        ds = load_csv(path)
        self.assertIn("Name", ds.headers)
        self.assertEqual(ds.rows[0]["Name"], "Alice")
        os.unlink(path)


# ── Inspector tests ───────────────────────────────────────────────────────────

class TestInspector(unittest.TestCase):

    def _make_dataset(self):
        path = _make_csv(
            [
                ["Alice", "20", "CS"],
                ["Bob", "22", "Math"],
                ["Carol", "21", "CS"],
                ["Bob", "22", "Math"],   # duplicate of row 2
                ["", "25", "Physics"],   # missing name
            ],
            headers=["Name", "Age", "Dept"]
        )
        ds = load_csv(path)
        os.unlink(path)
        return ds

    def test_classify_numeric(self):
        ds = self._make_dataset()
        types = classify_columns(ds)
        self.assertEqual(types["Age"], "integer")

    def test_classify_categorical(self):
        ds = self._make_dataset()
        types = classify_columns(ds)
        self.assertIn(types["Name"], ("categorical",))
        self.assertIn(types["Dept"], ("categorical",))

    def test_missing_values(self):
        ds = self._make_dataset()
        missing = missing_value_report(ds)
        self.assertEqual(missing["Name"]["count"], 1)
        self.assertEqual(missing["Age"]["count"], 0)

    def test_duplicate_detection(self):
        ds = self._make_dataset()
        dupes = duplicate_rows(ds)
        self.assertEqual(len(dupes), 1)
        self.assertEqual(dupes[0], 3)  # 0-based index of the duplicate

    def test_inspect_returns_expected_keys(self):
        ds = self._make_dataset()
        result = inspect(ds)
        for key in ("row_count", "col_count", "headers", "column_types",
                    "missing_values", "duplicate_count"):
            self.assertIn(key, result)


# ── Statistics tests ──────────────────────────────────────────────────────────

class TestStatistics(unittest.TestCase):

    def _make_numeric_dataset(self, values: list):
        rows = [[str(v)] for v in values]
        path = _make_csv(rows, headers=["Value"])
        ds = load_csv(path)
        os.unlink(path)
        return ds

    def test_numeric_values_extraction(self):
        ds = self._make_numeric_dataset([1, 2, 3, 4, 5])
        vals = _numeric_values(ds, "Value")
        self.assertEqual(vals, [1.0, 2.0, 3.0, 4.0, 5.0])

    def test_numeric_values_skips_empty(self):
        path = _make_csv([["1"], [""], ["3"]], headers=["V"])
        ds = load_csv(path)
        vals = _numeric_values(ds, "V")
        self.assertEqual(vals, [1.0, 3.0])
        os.unlink(path)

    def test_quartiles_simple(self):
        q = _quartiles([1, 2, 3, 4, 5])
        self.assertAlmostEqual(q["q2"], 3.0, places=2)
        # Linear interpolation (numpy-default method): Q1 at 25th percentile of [1,2,3,4,5]
        self.assertAlmostEqual(q["q1"], 2.0, places=2)
        self.assertAlmostEqual(q["q3"], 4.0, places=2)

    def test_quartiles_empty(self):
        q = _quartiles([])
        self.assertIsNone(q["q1"])

    def test_numeric_stats_mean(self):
        ds = self._make_numeric_dataset([10, 20, 30, 40, 50])
        s = numeric_stats(ds, "Value")
        self.assertAlmostEqual(s["mean"], 30.0)
        self.assertAlmostEqual(s["median"], 30.0)
        self.assertEqual(s["min"], 10.0)
        self.assertEqual(s["max"], 50.0)
        self.assertEqual(s["range"], 40.0)
        self.assertEqual(s["count"], 5)

    def test_numeric_stats_std(self):
        # For [2, 4, 4, 4, 5, 5, 7, 9], sample std (n-1) ≈ 2.138
        ds = self._make_numeric_dataset([2, 4, 4, 4, 5, 5, 7, 9])
        s = numeric_stats(ds, "Value")
        self.assertAlmostEqual(s["std"], 2.138, places=1)

    def test_categorical_stats(self):
        path = _make_csv(
            [["A"], ["B"], ["A"], ["C"], ["A"]],
            headers=["Category"]
        )
        ds = load_csv(path)
        s = categorical_stats(ds, "Category")
        self.assertEqual(s["top_value"], "A")
        self.assertEqual(s["top_count"], 3)
        self.assertEqual(s["unique_values"], 3)
        os.unlink(path)

    def test_analyze_all_separates_types(self):
        path = _make_csv(
            [["Alice", "20", "CS"], ["Bob", "22", "Math"]],
            headers=["Name", "Age", "Dept"]
        )
        ds = load_csv(path)
        result = analyze_all(ds)
        self.assertIn("numeric", result)
        self.assertIn("categorical", result)
        num_cols = [s["column"] for s in result["numeric"]]
        self.assertIn("Age", num_cols)
        os.unlink(path)


# ── Quality tests ─────────────────────────────────────────────────────────────

class TestQuality(unittest.TestCase):

    def _make_outlier_dataset(self):
        # Values: mostly 10–20, with one extreme outlier (200)
        path = _make_csv(
            [[str(v)] for v in [10, 12, 11, 13, 10, 12, 11, 200]],
            headers=["Score"]
        )
        ds = load_csv(path)
        os.unlink(path)
        return ds

    def test_outlier_detection(self):
        ds = self._make_outlier_dataset()
        result = detect_outliers_iqr(ds, "Score")
        self.assertEqual(result["count"], 1)
        self.assertIn(200.0, result["outliers"])

    def test_no_outliers(self):
        path = _make_csv(
            [[str(v)] for v in [5, 6, 7, 8, 9, 10]],
            headers=["V"]
        )
        ds = load_csv(path)
        result = detect_outliers_iqr(ds, "V")
        self.assertEqual(result["count"], 0)
        os.unlink(path)

    def test_empty_column_detection(self):
        path = _make_csv(
            [["Alice", ""], ["Bob", ""]],
            headers=["Name", "Notes"]
        )
        ds = load_csv(path)
        empty = detect_empty_columns(ds)
        self.assertIn("Notes", empty)
        self.assertNotIn("Name", empty)
        os.unlink(path)

    def test_mixed_type_detection(self):
        # 50% numeric, 50% text — should be flagged as mixed
        path = _make_csv(
            [["10"], ["20"], ["hello"], ["world"]],
            headers=["Messy"]
        )
        ds = load_csv(path)
        mixed = detect_mixed_type_columns(ds)
        self.assertEqual(len(mixed), 1)
        self.assertEqual(mixed[0]["column"], "Messy")
        os.unlink(path)

    def test_quality_score_perfect(self):
        path = _make_csv(
            [["Alice", "20"], ["Bob", "22"], ["Carol", "21"]],
            headers=["Name", "Age"]
        )
        ds = load_csv(path)
        result = analyze_quality(ds)
        self.assertGreaterEqual(result["quality_score"], 90)
        os.unlink(path)

    def test_quality_score_bad(self):
        # All missing, duplicates present
        path = _make_csv(
            [["", ""], ["", ""], ["", ""]],
            headers=["A", "B"]
        )
        ds = load_csv(path)
        result = analyze_quality(ds)
        self.assertLess(result["quality_score"], 80)
        os.unlink(path)


# ── Edge-case tests ───────────────────────────────────────────────────────────

class TestEdgeCases(unittest.TestCase):

    def test_single_row(self):
        path = _make_csv([["Alice", "20"]], headers=["Name", "Age"])
        ds = load_csv(path)
        self.assertEqual(len(ds), 1)
        result = inspect(ds)
        self.assertEqual(result["row_count"], 1)
        os.unlink(path)

    def test_all_missing_column(self):
        path = _make_csv(
            [["Alice", ""], ["Bob", ""]],
            headers=["Name", "Age"]
        )
        ds = load_csv(path)
        types = classify_columns(ds)
        self.assertEqual(types["Age"], "empty")
        os.unlink(path)

    def test_numeric_column_with_some_text(self):
        path = _make_csv(
            [["10"], ["20"], ["N/A"], ["30"]],
            headers=["Score"]
        )
        ds = load_csv(path)
        vals = _numeric_values(ds, "Score")
        # "N/A" should be silently skipped
        self.assertEqual(len(vals), 3)
        os.unlink(path)

    def test_large_dataset_performance(self):
        import time
        rows = [[str(i), str(i * 1.5), "cat_" + str(i % 5)] for i in range(5000)]
        path = _make_csv(rows, headers=["ID", "Value", "Category"])
        ds = load_csv(path)

        start = time.time()
        result = analyze_all(ds)
        elapsed = time.time() - start

        self.assertLess(elapsed, 10.0, "analyze_all took more than 10 seconds on 5000 rows")
        os.unlink(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
