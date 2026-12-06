"""
report.py — PDF report generation using ReportLab.

Assembles a comprehensive analysis report:
  - Dataset overview
  - Statistical summaries
  - Data quality findings
  - Embedded charts
"""

import os
import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, Image, PageBreak,
    )
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

from datacanvas.loader import DataSet
from datacanvas.inspector import inspect
from datacanvas.statistics import analyze_all
from datacanvas.quality import analyze_quality
from datacanvas.visualizer import generate_all


# ── Colors ───────────────────────────────────────────────────────────────────

C_BLUE = colors.HexColor("#2D6A9F")
C_ORANGE = colors.HexColor("#E05C2D")
C_LIGHT = colors.HexColor("#EEF3FA")
C_GRID = colors.HexColor("#DDE3ED")
C_TEXT = colors.HexColor("#1A2535")
C_WHITE = colors.white


def generate_report(dataset: DataSet, output_dir: str) -> str:
    """
    Generate a full PDF analysis report.

    Returns the path to the created PDF file.
    """
    if not HAS_REPORTLAB:
        raise ImportError(
            "reportlab is required for PDF reports. "
            "Install it with: pip install reportlab"
        )

    os.makedirs(output_dir, exist_ok=True)
    charts_dir = os.path.join(output_dir, "charts")

    print("  Generating charts…")
    chart_paths = generate_all(dataset, charts_dir)
    png_paths = [p for p in chart_paths if p.endswith(".png")]
    print(f"  Generated {len(png_paths)} chart(s).")

    print("  Running analysis…")
    inspection = inspect(dataset)
    stats = analyze_all(dataset)
    quality = analyze_quality(dataset)

    pdf_path = os.path.join(output_dir, f"report_{dataset.filename.replace('.csv', '')}.pdf")
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"DataCanvas Report — {dataset.filename}",
    )

    styles = _build_styles()
    story = []

    # ── Cover / header ────────────────────────────────────────────────────────
    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph("DataCanvas", styles["cover_brand"]))
    story.append(Paragraph("Automated Data Analysis Report", styles["cover_subtitle"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(HRFlowable(width="100%", thickness=2, color=C_BLUE))
    story.append(Spacer(1, 0.3 * cm))

    generated_at = datetime.datetime.now().strftime("%B %d, %Y at %H:%M")
    story.append(Paragraph(f"File: <b>{dataset.filename}</b>", styles["meta"]))
    story.append(Paragraph(f"Generated: {generated_at}", styles["meta"]))
    story.append(Spacer(1, 1 * cm))

    # ── 1. Dataset Overview ───────────────────────────────────────────────────
    story.append(Paragraph("1. Dataset Overview", styles["h1"]))
    story.append(Spacer(1, 0.3 * cm))

    overview_data = [
        ["Metric", "Value"],
        ["File", dataset.filename],
        ["Rows", f"{inspection['row_count']:,}"],
        ["Columns", str(inspection["col_count"])],
        ["Numeric columns", str(len(inspection["numeric_columns"]))],
        ["Categorical columns", str(len(inspection["categorical_columns"]))],
        ["Duplicate rows", str(inspection["duplicate_count"])],
        ["Columns with missing values", str(len(inspection["cols_with_missing"]))],
    ]
    story.append(_build_table(overview_data, styles))
    story.append(Spacer(1, 0.6 * cm))

    # Column type table
    story.append(Paragraph("Column Summary", styles["h2"]))
    col_data = [["Column", "Type", "Missing", "Missing %"]]
    for col in inspection["headers"]:
        ctype = inspection["column_types"].get(col, "?")
        miss = inspection["missing_values"].get(col, {})
        col_data.append([
            col,
            ctype,
            str(miss.get("count", 0)),
            f"{miss.get('percent', 0):.1f}%",
        ])
    story.append(_build_table(col_data, styles, header_color=C_LIGHT))
    story.append(Spacer(1, 0.4 * cm))

    # ── 2. Statistical Analysis ───────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("2. Statistical Analysis", styles["h1"]))
    story.append(Spacer(1, 0.3 * cm))

    if stats["numeric"]:
        story.append(Paragraph("Numeric Columns", styles["h2"]))
        num_data = [["Column", "Count", "Mean", "Median", "Std Dev", "Min", "Max", "IQR"]]
        for s in stats["numeric"]:
            if "error" in s:
                continue
            num_data.append([
                s["column"],
                str(s["count"]),
                f"{s['mean']:.3f}",
                f"{s['median']:.3f}",
                f"{s['std']:.3f}",
                f"{s['min']:.3f}",
                f"{s['max']:.3f}",
                f"{s['iqr']:.3f}",
            ])
        story.append(_build_table(num_data, styles, header_color=C_LIGHT, small=True))
        story.append(Spacer(1, 0.6 * cm))

    if stats["categorical"]:
        story.append(Paragraph("Categorical Columns", styles["h2"]))
        for s in stats["categorical"]:
            story.append(Paragraph(f"<b>{s['column']}</b>", styles["body"]))
            cat_items = [["Value", "Count", "Percentage"]]
            for val, count in list(s["frequency"].items())[:15]:
                pct = s["frequency_pct"].get(val, 0)
                cat_items.append([str(val), str(count), f"{pct:.1f}%"])
            story.append(_build_table(cat_items, styles, header_color=C_LIGHT, small=True))
            story.append(Spacer(1, 0.3 * cm))

    # ── 3. Data Quality ───────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("3. Data Quality", styles["h1"]))
    story.append(Spacer(1, 0.3 * cm))

    score = quality["quality_score"]
    grade = (
        "Excellent" if score >= 90
        else "Good" if score >= 75
        else "Fair" if score >= 55
        else "Poor"
    )
    story.append(Paragraph(
        f"Overall Quality Score: <b>{score}/100</b> — {grade}",
        styles["highlight"]
    ))
    story.append(Spacer(1, 0.4 * cm))

    # Missing values
    story.append(Paragraph("Missing Values", styles["h2"]))
    if quality["total_missing_cells"] == 0:
        story.append(Paragraph("✓  No missing values found.", styles["good"]))
    else:
        story.append(Paragraph(
            f"Total missing cells: {quality['total_missing_cells']} "
            f"({quality['missing_pct']:.2f}% of all data)",
            styles["body"]
        ))
        miss_data = [["Column", "Missing Count", "Missing %"]]
        for col, info in quality["missing"].items():
            if info["count"] > 0:
                miss_data.append([col, str(info["count"]), f"{info['percent']:.1f}%"])
        story.append(_build_table(miss_data, styles, header_color=C_LIGHT))

    story.append(Spacer(1, 0.4 * cm))

    # Duplicates
    story.append(Paragraph("Duplicate Rows", styles["h2"]))
    if quality["duplicate_count"] == 0:
        story.append(Paragraph("✓  No duplicate rows found.", styles["good"]))
    else:
        story.append(Paragraph(
            f"⚠  {quality['duplicate_count']} duplicate row(s) detected. "
            "Consider reviewing and removing them before analysis.",
            styles["warning"]
        ))

    story.append(Spacer(1, 0.4 * cm))

    # Outliers
    story.append(Paragraph("Outlier Detection (IQR Method)", styles["h2"]))
    story.append(Paragraph(
        "Note: Outliers are flagged for investigation, not automatically treated as errors. "
        "A correlation does not establish causation, and an outlier may represent "
        "a genuine extreme value in the real world.",
        styles["note"]
    ))
    story.append(Spacer(1, 0.2 * cm))

    any_outliers = any(r["count"] > 0 for r in quality["outliers"].values())
    if not any_outliers:
        story.append(Paragraph("✓  No outliers detected in any numeric column.", styles["good"]))
    else:
        out_data = [["Column", "Outlier Count", "Lower Fence", "Upper Fence", "IQR"]]
        for col, r in quality["outliers"].items():
            if r["count"] > 0:
                out_data.append([
                    col,
                    str(r["count"]),
                    f"{r['lower_fence']:.3f}",
                    f"{r['upper_fence']:.3f}",
                    f"{r['iqr']:.3f}",
                ])
        story.append(_build_table(out_data, styles, header_color=C_LIGHT))

    # ── 4. Charts ─────────────────────────────────────────────────────────────
    if png_paths:
        story.append(PageBreak())
        story.append(Paragraph("4. Visualizations", styles["h1"]))
        story.append(Spacer(1, 0.4 * cm))

        for path in png_paths:
            chart_name = os.path.splitext(os.path.basename(path))[0].replace("_", " ").title()
            story.append(Paragraph(chart_name, styles["h2"]))
            try:
                img = Image(path, width=15 * cm, height=9 * cm)
                img.hAlign = "LEFT"
                story.append(img)
            except Exception:
                story.append(Paragraph(f"[Chart: {path}]", styles["note"]))
            story.append(Spacer(1, 0.6 * cm))

    # ── Build ─────────────────────────────────────────────────────────────────
    doc.build(story)
    return pdf_path


# ── Style helpers ─────────────────────────────────────────────────────────────

def _build_styles():
    base = getSampleStyleSheet()
    return {
        "cover_brand": ParagraphStyle(
            "cover_brand", fontSize=28, textColor=C_BLUE,
            fontName="Helvetica-Bold", leading=34, spaceAfter=4
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle", fontSize=14, textColor=C_TEXT,
            fontName="Helvetica", leading=18
        ),
        "meta": ParagraphStyle(
            "meta", fontSize=9, textColor=colors.grey,
            fontName="Helvetica", leading=13
        ),
        "h1": ParagraphStyle(
            "h1", fontSize=14, textColor=C_BLUE,
            fontName="Helvetica-Bold", leading=18, spaceAfter=6, spaceBefore=10
        ),
        "h2": ParagraphStyle(
            "h2", fontSize=11, textColor=C_TEXT,
            fontName="Helvetica-Bold", leading=14, spaceAfter=4, spaceBefore=8
        ),
        "body": ParagraphStyle(
            "body", fontSize=9, textColor=C_TEXT,
            fontName="Helvetica", leading=13
        ),
        "note": ParagraphStyle(
            "note", fontSize=8, textColor=colors.grey,
            fontName="Helvetica-Oblique", leading=12
        ),
        "highlight": ParagraphStyle(
            "highlight", fontSize=11, textColor=C_BLUE,
            fontName="Helvetica-Bold", leading=15
        ),
        "good": ParagraphStyle(
            "good", fontSize=9, textColor=colors.HexColor("#2DA64A"),
            fontName="Helvetica", leading=13
        ),
        "warning": ParagraphStyle(
            "warning", fontSize=9, textColor=C_ORANGE,
            fontName="Helvetica", leading=13
        ),
    }


def _build_table(data: list, styles, header_color=None, small: bool = False):
    """Build a styled ReportLab table from a list of rows."""
    font_size = 7.5 if small else 9
    t = Table(data, repeatRows=1)
    style_cmds = [
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 0), (-1, 0), C_BLUE),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, C_GRID),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_WHITE, C_LIGHT]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, C_BLUE),
    ]
    if header_color:
        style_cmds.append(("BACKGROUND", (0, 0), (-1, 0), header_color))

    t.setStyle(TableStyle(style_cmds))
    return t
