#!/usr/bin/env python3
"""
project.py — DataCanvas CLI entry point.

Usage:
    python project.py inspect data.csv
    python project.py stats data.csv
    python project.py graph data.csv --type histogram --column Age
    python project.py graph data.csv --type bar --x Department --y GPA
    python project.py graph data.csv --type scatter --x Age --y Score
    python project.py quality data.csv
    python project.py report data.csv --output results/
    python project.py visualize data.csv --all
"""

import argparse
import os
import sys


def _require_file(path: str) -> None:
    """Validate the input file before importing heavy modules."""
    if not path:
        print("Error: No input file specified.", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(path):
        print(f"Error: File not found: '{path}'", file=sys.stderr)
        sys.exit(1)
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".csv", ".tsv", ".txt"):
        print(f"Error: Unsupported file type '{ext}'. DataCanvas reads CSV files.", file=sys.stderr)
        sys.exit(1)


def cmd_inspect(args):
    from datacanvas.loader import load_csv
    from datacanvas.inspector import inspect, print_inspection

    dataset = load_csv(args.file)
    result = inspect(dataset)
    print_inspection(result)


def cmd_stats(args):
    from datacanvas.loader import load_csv
    from datacanvas.statistics import analyze_all, print_stats

    dataset = load_csv(args.file)
    result = analyze_all(dataset)
    print_stats(result)


def cmd_graph(args):
    from datacanvas.loader import load_csv
    from datacanvas.inspector import classify_columns
    import datacanvas.visualizer as viz

    dataset = load_csv(args.file)
    output_dir = args.output or "output"
    os.makedirs(output_dir, exist_ok=True)

    chart_type = args.type.lower()
    saved = []

    try:
        if chart_type == "histogram":
            if not args.column:
                # Default: first numeric column
                col_types = classify_columns(dataset)
                col = next(
                    (c for c, t in col_types.items() if t in ("numeric", "integer")), None
                )
                if not col:
                    print("Error: No numeric column found. Use --column to specify one.")
                    sys.exit(1)
            else:
                col = args.column
            saved = viz.histogram(dataset, col, output_dir)

        elif chart_type == "bar":
            if not args.x or not args.y:
                print("Error: Bar chart requires --x (category column) and --y (value column).")
                sys.exit(1)
            saved = viz.bar_chart(dataset, args.x, args.y, output_dir)

        elif chart_type == "line":
            if not args.x or not args.y:
                print("Error: Line chart requires --x and --y.")
                sys.exit(1)
            saved = viz.line_chart(dataset, args.x, args.y, output_dir)

        elif chart_type == "scatter":
            if not args.x or not args.y:
                print("Error: Scatter plot requires --x and --y.")
                sys.exit(1)
            saved = viz.scatter_plot(dataset, args.x, args.y, output_dir,
                                     color_col=args.color)

        elif chart_type == "pie":
            if not args.column:
                col_types = classify_columns(dataset)
                col = next(
                    (c for c, t in col_types.items() if t == "categorical"), None
                )
                if not col:
                    print("Error: No categorical column found. Use --column to specify one.")
                    sys.exit(1)
            else:
                col = args.column
            saved = viz.pie_chart(dataset, col, output_dir)

        elif chart_type in ("box", "boxplot"):
            if not args.column:
                col_types = classify_columns(dataset)
                col = next(
                    (c for c, t in col_types.items() if t in ("numeric", "integer")), None
                )
                if not col:
                    print("Error: No numeric column found. Use --column to specify one.")
                    sys.exit(1)
            else:
                col = args.column
            saved = viz.box_plot(dataset, col, output_dir, group_col=args.group)

        elif chart_type in ("heatmap", "correlation"):
            saved = viz.correlation_heatmap(dataset, output_dir)

        else:
            print(f"Error: Unknown chart type '{chart_type}'.")
            print("Supported types: histogram, bar, line, scatter, pie, box, heatmap")
            sys.exit(1)

    except (ValueError, ImportError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if saved:
        print(f"\n  ✓  Chart saved to:")
        for path in saved:
            print(f"       {path}")
    print()


def cmd_quality(args):
    from datacanvas.loader import load_csv
    from datacanvas.quality import analyze_quality, print_quality

    dataset = load_csv(args.file)
    result = analyze_quality(dataset)
    print_quality(result)


def cmd_report(args):
    from datacanvas.loader import load_csv
    from datacanvas.report import generate_report

    dataset = load_csv(args.file)
    output_dir = args.output or f"output_{dataset.filename.replace('.csv', '')}"

    print(f"\n  DataCanvas — Generating report for '{dataset.filename}'…")
    try:
        pdf_path = generate_report(dataset, output_dir)
        print(f"\n  ✓  Report saved to: {pdf_path}")
        print(f"     Charts saved to: {os.path.join(output_dir, 'charts')}/")
    except ImportError as e:
        print(f"\n  Error: {e}", file=sys.stderr)
        sys.exit(1)
    print()


def cmd_visualize(args):
    from datacanvas.loader import load_csv
    from datacanvas.visualizer import generate_all

    dataset = load_csv(args.file)
    output_dir = args.output or "output"

    print(f"\n  DataCanvas — Generating all charts for '{dataset.filename}'…")
    try:
        saved = generate_all(dataset, output_dir)
        png = [p for p in saved if p.endswith(".png")]
        print(f"\n  ✓  Generated {len(png)} chart(s) in '{output_dir}/':")
        for path in png:
            print(f"       {path}")
    except ImportError as e:
        print(f"\n  Error: {e}", file=sys.stderr)
        sys.exit(1)
    print()


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project.py",
        description=(
            "DataCanvas — Command-line data analysis and visualization toolkit.\n"
            "Turn raw CSV datasets into statistical insights, graphs, and PDF reports."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python project.py inspect students.csv
  python project.py stats students.csv
  python project.py graph students.csv --type histogram --column Age
  python project.py graph students.csv --type bar --x Department --y GPA
  python project.py graph students.csv --type scatter --x GPA --y Score --color Department
  python project.py graph students.csv --type pie --column Department
  python project.py graph students.csv --type box --column GPA --group Department
  python project.py graph students.csv --type heatmap
  python project.py quality students.csv
  python project.py report students.csv --output results/
  python project.py visualize students.csv --all
        """,
    )

    subparsers = parser.add_subparsers(dest="command", metavar="command")
    subparsers.required = True

    # inspect
    p_inspect = subparsers.add_parser("inspect", help="Inspect dataset structure and columns")
    p_inspect.add_argument("file", help="Path to CSV file")

    # stats
    p_stats = subparsers.add_parser("stats", help="Calculate statistical summaries")
    p_stats.add_argument("file", help="Path to CSV file")

    # graph
    p_graph = subparsers.add_parser("graph", help="Generate a specific graph")
    p_graph.add_argument("file", help="Path to CSV file")
    p_graph.add_argument(
        "--type", required=True,
        help="Chart type: histogram | bar | line | scatter | pie | box | heatmap",
    )
    p_graph.add_argument("--column", help="Column name (for histogram, pie, box)")
    p_graph.add_argument("--x", help="X-axis column (for bar, line, scatter)")
    p_graph.add_argument("--y", help="Y-axis column (for bar, line, scatter)")
    p_graph.add_argument("--color", help="Color-coding column (for scatter)")
    p_graph.add_argument("--group", help="Grouping column (for box plot)")
    p_graph.add_argument("--output", default="output", help="Output directory")

    # quality
    p_quality = subparsers.add_parser("quality", help="Analyze data quality")
    p_quality.add_argument("file", help="Path to CSV file")

    # report
    p_report = subparsers.add_parser("report", help="Generate complete PDF report")
    p_report.add_argument("file", help="Path to CSV file")
    p_report.add_argument("--output", default=None, help="Output directory (default: output_<filename>)")

    # visualize
    p_viz = subparsers.add_parser("visualize", help="Generate all charts automatically")
    p_viz.add_argument("file", help="Path to CSV file")
    p_viz.add_argument("--all", action="store_true", help="Generate all supported chart types")
    p_viz.add_argument("--output", default="output", help="Output directory")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    # Validate file for all commands that need one
    if hasattr(args, "file"):
        _require_file(args.file)

    dispatch = {
        "inspect":   cmd_inspect,
        "stats":     cmd_stats,
        "graph":     cmd_graph,
        "quality":   cmd_quality,
        "report":    cmd_report,
        "visualize": cmd_visualize,
    }

    try:
        dispatch[args.command](args)
    except FileNotFoundError as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nUnexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
