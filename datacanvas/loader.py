"""
loader.py — CSV dataset loading and validation.

Responsible for reading CSV files into a structured format
that the rest of DataCanvas can work with.
"""

import csv
import os


class DataSet:
    """Holds a loaded CSV dataset with its headers and rows."""

    def __init__(self, filepath: str, headers: list[str], rows: list[dict]):
        self.filepath = filepath
        self.filename = os.path.basename(filepath)
        self.headers = headers
        self.rows = rows  # list of dicts: {header: value}

    def __len__(self):
        return len(self.rows)

    def __repr__(self):
        return f"DataSet('{self.filename}', {len(self.rows)} rows, {len(self.headers)} cols)"


def load_csv(filepath: str) -> DataSet:
    """
    Load a CSV file and return a DataSet.

    Raises:
        FileNotFoundError: if the file does not exist.
        ValueError: if the file is empty, not a CSV, or has no headers.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: '{filepath}'")

    ext = os.path.splitext(filepath)[1].lower()
    if ext not in (".csv", ".tsv", ".txt"):
        raise ValueError(
            f"Unsupported file type '{ext}'. DataCanvas currently reads CSV files."
        )

    file_size = os.path.getsize(filepath)
    if file_size == 0:
        raise ValueError(f"File '{filepath}' is empty.")

    # Detect delimiter
    delimiter = _detect_delimiter(filepath)

    rows = []
    headers = []

    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=delimiter)

        if reader.fieldnames is None:
            raise ValueError(f"Could not read headers from '{filepath}'.")

        # Strip whitespace from header names
        headers = [h.strip() for h in reader.fieldnames if h is not None]

        for row in reader:
            clean_row = {}
            for key, value in row.items():
                if key is None:
                    continue
                clean_key = key.strip()
                clean_row[clean_key] = value.strip() if value is not None else ""
            rows.append(clean_row)

    if not headers:
        raise ValueError(f"No column headers found in '{filepath}'.")

    return DataSet(filepath, headers, rows)


def _detect_delimiter(filepath: str) -> str:
    """Sniff the CSV delimiter. Defaults to comma."""
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)

    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        return ","
