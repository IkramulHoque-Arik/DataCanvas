"""
visualizer.py — Graph generation using Matplotlib.

Generates bar, line, histogram, scatter, pie, and box plots
from dataset columns. Saves PNG and SVG outputs automatically.
"""

import os
import math

try:
    import matplotlib
    matplotlib.use("Agg")  # Non-interactive backend (no display needed)
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

from datacanvas.loader import DataSet
from datacanvas.inspector import classify_columns
from datacanvas.statistics import _numeric_values, categorical_stats


# ── Palette & style ──────────────────────────────────────────────────────────

PALETTE = [
    "#2D6A9F", "#E05C2D", "#2DA64A", "#9B3DB8",
    "#D4A017", "#1AABB5", "#C23B6E", "#555555",
]
BACKGROUND = "#F7F9FC"
GRID_COLOR = "#DDE3ED"
TEXT_COLOR = "#1A2535"
ACCENT = "#2D6A9F"


def _style_axes(ax, title: str = "", xlabel: str = "", ylabel: str = ""):
    """Apply consistent styling to a matplotlib Axes object."""
    ax.set_facecolor(BACKGROUND)
    ax.tick_params(colors=TEXT_COLOR, labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.8, linestyle="--")
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=TEXT_COLOR, fontsize=11, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=TEXT_COLOR, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=TEXT_COLOR, fontsize=9)


def _save(fig, output_dir: str, name: str) -> list[str]:
    """Save a figure as PNG and SVG, return paths."""
    os.makedirs(output_dir, exist_ok=True)
    paths = []
    for fmt in ("png", "svg"):
        path = os.path.join(output_dir, f"{name}.{fmt}")
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=BACKGROUND)
        paths.append(path)
    plt.close(fig)
    return paths


# ── Individual chart types ───────────────────────────────────────────────────

def bar_chart(dataset: DataSet, x_col: str, y_col: str, output_dir: str) -> list[str]:
    """Bar chart: x_col categorical, y_col numeric (summed or counted per category)."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required. Install it with: pip install matplotlib")

    # Aggregate: sum of y per unique x
    aggregated: dict[str, float] = {}
    for row in dataset.rows:
        xval = row.get(x_col, "")
        yraw = row.get(y_col, "")
        if xval == "" or yraw == "":
            continue
        try:
            aggregated[xval] = aggregated.get(xval, 0.0) + float(yraw)
        except ValueError:
            pass

    if not aggregated:
        raise ValueError(f"No plottable data found for columns '{x_col}' and '{y_col}'.")

    # Sort by value descending, limit to top 20
    items = sorted(aggregated.items(), key=lambda kv: kv[1], reverse=True)[:20]
    labels, values = zip(*items)

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(BACKGROUND)
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]
    bars = ax.bar(labels, values, color=colors, width=0.6, edgecolor="white", linewidth=0.5)

    # Value labels on bars
    for bar, v in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(values) * 0.01,
            f"{v:,.0f}",
            ha="center", va="bottom", fontsize=8, color=TEXT_COLOR,
        )

    _style_axes(ax, title=f"{y_col} by {x_col}", xlabel=x_col, ylabel=y_col)
    if len(labels) > 8:
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)

    name = f"bar_{x_col}_{y_col}".replace(" ", "_")
    return _save(fig, output_dir, name)


def histogram(dataset: DataSet, col: str, output_dir: str, bins: int = 20) -> list[str]:
    """Histogram of a numeric column."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    values = _numeric_values(dataset, col)
    if len(values) < 2:
        raise ValueError(f"Column '{col}' has fewer than 2 numeric values — cannot plot histogram.")

    fig, ax = plt.subplots(figsize=(9, 5))
    fig.patch.set_facecolor(BACKGROUND)

    n, bin_edges, patches = ax.hist(
        values, bins=bins, color=ACCENT, edgecolor="white", linewidth=0.6, alpha=0.85
    )

    # Color bars by frequency
    max_n = max(n) if max(n) > 0 else 1
    for patch, count in zip(patches, n):
        patch.set_facecolor(
            plt.cm.Blues(0.35 + 0.6 * count / max_n)
        )

    _style_axes(ax, title=f"Distribution of {col}", xlabel=col, ylabel="Frequency")

    # Annotate mean
    mean_val = sum(values) / len(values)
    ax.axvline(mean_val, color="#E05C2D", linewidth=1.5, linestyle="--", label=f"Mean: {mean_val:.2f}")
    ax.legend(fontsize=9)

    name = f"histogram_{col}".replace(" ", "_")
    return _save(fig, output_dir, name)


def line_chart(dataset: DataSet, x_col: str, y_col: str, output_dir: str) -> list[str]:
    """Line chart: x_col is ordered labels, y_col is numeric."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    pairs = []
    for row in dataset.rows:
        xval = row.get(x_col, "")
        yraw = row.get(y_col, "")
        if xval == "" or yraw == "":
            continue
        try:
            pairs.append((xval, float(yraw)))
        except ValueError:
            pass

    if len(pairs) < 2:
        raise ValueError(f"Not enough data to draw a line chart for '{x_col}' vs '{y_col}'.")

    xs, ys = zip(*pairs)

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(BACKGROUND)

    ax.plot(range(len(xs)), ys, color=ACCENT, linewidth=2, marker="o",
            markersize=5, markerfacecolor="white", markeredgecolor=ACCENT, markeredgewidth=1.5)
    ax.fill_between(range(len(xs)), ys, alpha=0.12, color=ACCENT)

    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels(xs, rotation=35, ha="right", fontsize=8)

    _style_axes(ax, title=f"{y_col} over {x_col}", xlabel=x_col, ylabel=y_col)

    name = f"line_{x_col}_{y_col}".replace(" ", "_")
    return _save(fig, output_dir, name)


def scatter_plot(dataset: DataSet, x_col: str, y_col: str, output_dir: str,
                 color_col: str = None) -> list[str]:
    """Scatter plot of two numeric columns. Optionally color-coded by a third column."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    xs, ys, color_labels = [], [], []
    for row in dataset.rows:
        xr = row.get(x_col, "")
        yr = row.get(y_col, "")
        if xr == "" or yr == "":
            continue
        try:
            xs.append(float(xr))
            ys.append(float(yr))
            color_labels.append(row.get(color_col, "") if color_col else "")
        except ValueError:
            pass

    if len(xs) < 2:
        raise ValueError(f"Not enough numeric data to scatter '{x_col}' vs '{y_col}'.")

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(BACKGROUND)

    if color_col and any(color_labels):
        unique = list(dict.fromkeys(color_labels))  # preserve order
        for i, label in enumerate(unique):
            idxs = [j for j, l in enumerate(color_labels) if l == label]
            ax.scatter(
                [xs[j] for j in idxs], [ys[j] for j in idxs],
                label=label, color=PALETTE[i % len(PALETTE)],
                alpha=0.75, s=50, edgecolors="white", linewidth=0.5
            )
        ax.legend(title=color_col, fontsize=8, title_fontsize=9)
    else:
        ax.scatter(xs, ys, color=ACCENT, alpha=0.65, s=50,
                   edgecolors="white", linewidth=0.5)

    _style_axes(ax, title=f"{y_col} vs {x_col}", xlabel=x_col, ylabel=y_col)

    name = f"scatter_{x_col}_{y_col}".replace(" ", "_")
    return _save(fig, output_dir, name)


def pie_chart(dataset: DataSet, col: str, output_dir: str) -> list[str]:
    """Pie chart showing distribution of a categorical column."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    stats = categorical_stats(dataset, col)
    freq = stats["frequency"]

    if not freq:
        raise ValueError(f"No data to plot for column '{col}'.")

    # Merge small slices (<2%) into "Other"
    total = sum(freq.values())
    main = {k: v for k, v in freq.items() if v / total >= 0.02}
    other_total = total - sum(main.values())
    if other_total > 0:
        main["Other"] = other_total

    # Limit to 10 slices
    if len(main) > 10:
        sorted_items = sorted(main.items(), key=lambda kv: kv[1], reverse=True)
        kept = dict(sorted_items[:9])
        kept["Other"] = sum(v for _, v in sorted_items[9:])
        main = kept

    labels = list(main.keys())
    values = list(main.values())
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(BACKGROUND)

    wedges, texts, autotexts = ax.pie(
        values, labels=None, colors=colors,
        autopct="%1.1f%%", startangle=140,
        pctdistance=0.75, wedgeprops={"edgecolor": "white", "linewidth": 1.2}
    )
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("white")

    ax.legend(wedges, labels, loc="lower center", ncol=3, fontsize=8,
              bbox_to_anchor=(0.5, -0.15))
    ax.set_title(f"Distribution of {col}", color=TEXT_COLOR,
                 fontsize=11, fontweight="bold")
    ax.axis("equal")

    name = f"pie_{col}".replace(" ", "_")
    return _save(fig, output_dir, name)


def box_plot(dataset: DataSet, col: str, output_dir: str, group_col: str = None) -> list[str]:
    """Box plot for a numeric column, optionally grouped by a categorical column."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    if group_col:
        groups: dict[str, list[float]] = {}
        for row in dataset.rows:
            g = row.get(group_col, "")
            raw = row.get(col, "")
            if g == "" or raw == "":
                continue
            try:
                groups.setdefault(g, []).append(float(raw))
            except ValueError:
                pass

        if not groups:
            raise ValueError(f"No plottable data for '{col}' grouped by '{group_col}'.")

        data = list(groups.values())
        labels = list(groups.keys())
        title = f"{col} by {group_col}"
    else:
        values = _numeric_values(dataset, col)
        if len(values) < 4:
            raise ValueError(f"Not enough data to draw a box plot for '{col}'.")
        data = [values]
        labels = [col]
        title = f"Box Plot — {col}"

    fig, ax = plt.subplots(figsize=(max(6, len(data) * 1.5), 5))
    fig.patch.set_facecolor(BACKGROUND)

    bp = ax.boxplot(
        data, tick_labels=labels, patch_artist=True, notch=False,
        medianprops={"color": "#E05C2D", "linewidth": 2},
        whiskerprops={"color": TEXT_COLOR, "linewidth": 1},
        capprops={"color": TEXT_COLOR, "linewidth": 1.5},
        flierprops={"marker": "o", "color": "#9B3DB8", "markersize": 4, "alpha": 0.6},
    )
    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(PALETTE[i % len(PALETTE)])
        patch.set_alpha(0.75)

    _style_axes(ax, title=title, ylabel=col)
    if len(labels) > 6:
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)

    name = f"box_{col}".replace(" ", "_")
    if group_col:
        name += f"_by_{group_col}"
    name = name.replace(" ", "_")
    return _save(fig, output_dir, name)


def correlation_heatmap(dataset: DataSet, output_dir: str) -> list[str]:
    """Correlation heatmap for all numeric columns."""
    if not HAS_MATPLOTLIB:
        raise ImportError("matplotlib is required.")

    from datacanvas.inspector import classify_columns
    col_types = classify_columns(dataset)
    num_cols = [c for c, t in col_types.items() if t in ("numeric", "integer")]

    if len(num_cols) < 2:
        raise ValueError("Need at least 2 numeric columns for a correlation heatmap.")

    # Build value matrix
    col_data = {c: _numeric_values(dataset, c) for c in num_cols}
    n = len(num_cols)

    def corr(a: list[float], b: list[float]) -> float:
        """Pearson correlation — requires equal-length arrays."""
        if len(a) < 2 or len(a) != len(b):
            return float("nan")
        mean_a = sum(a) / len(a)
        mean_b = sum(b) / len(b)
        num = sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b))
        den_a = math.sqrt(sum((x - mean_a) ** 2 for x in a))
        den_b = math.sqrt(sum((y - mean_b) ** 2 for y in b))
        if den_a == 0 or den_b == 0:
            return float("nan")
        return num / (den_a * den_b)

    # Pairwise correlation using min-length intersection
    matrix = []
    for ci in num_cols:
        row_corr = []
        for cj in num_cols:
            paired = [
                (a, b)
                for ra, rb in zip(dataset.rows, dataset.rows)
                for a, b in [(ra.get(ci, ""), rb.get(cj, ""))]
                if a != "" and b != ""
            ]
            # Simpler: use full column values directly (same row alignment)
            vals_i = []
            vals_j = []
            for row in dataset.rows:
                ri, rj = row.get(ci, ""), row.get(cj, "")
                if ri == "" or rj == "":
                    continue
                try:
                    vals_i.append(float(ri))
                    vals_j.append(float(rj))
                except ValueError:
                    pass
            row_corr.append(corr(vals_i, vals_j))
        matrix.append(row_corr)

    fig, ax = plt.subplots(figsize=(max(6, n), max(5, n - 1)))
    fig.patch.set_facecolor(BACKGROUND)

    im = ax.imshow(matrix, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    plt.colorbar(im, ax=ax, shrink=0.8)

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(num_cols, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(num_cols, fontsize=8)

    for i in range(n):
        for j in range(n):
            val = matrix[i][j]
            if math.isnan(val):
                label = "N/A"
            else:
                label = f"{val:.2f}"
            ax.text(j, i, label, ha="center", va="center",
                    fontsize=7, color="white" if abs(val) > 0.6 else TEXT_COLOR)

    ax.set_title("Correlation Heatmap", color=TEXT_COLOR, fontsize=11, fontweight="bold")
    plt.tight_layout()

    return _save(fig, output_dir, "correlation_heatmap")


def generate_all(dataset: DataSet, output_dir: str) -> list[str]:
    """
    Auto-generate a sensible set of charts for the dataset.
    Returns list of all saved file paths.
    """
    from datacanvas.inspector import classify_columns
    col_types = classify_columns(dataset)
    num_cols = [c for c, t in col_types.items() if t in ("numeric", "integer")]
    cat_cols = [c for c, t in col_types.items() if t == "categorical"]

    saved = []

    # Histogram for each numeric column
    for col in num_cols[:5]:
        try:
            saved.extend(histogram(dataset, col, output_dir))
        except ValueError:
            pass

    # Bar chart: first categorical x first numeric
    if cat_cols and num_cols:
        try:
            saved.extend(bar_chart(dataset, cat_cols[0], num_cols[0], output_dir))
        except ValueError:
            pass

    # Scatter: first two numeric columns
    if len(num_cols) >= 2:
        try:
            color = cat_cols[0] if cat_cols else None
            saved.extend(scatter_plot(dataset, num_cols[0], num_cols[1], output_dir, color_col=color))
        except ValueError:
            pass

    # Box plot for each numeric column
    for col in num_cols[:4]:
        try:
            group = cat_cols[0] if cat_cols else None
            saved.extend(box_plot(dataset, col, output_dir, group_col=group))
        except ValueError:
            pass

    # Pie chart for each categorical column (up to 2)
    for col in cat_cols[:2]:
        try:
            saved.extend(pie_chart(dataset, col, output_dir))
        except ValueError:
            pass

    # Correlation heatmap
    if len(num_cols) >= 2:
        try:
            saved.extend(correlation_heatmap(dataset, output_dir))
        except ValueError:
            pass

    return saved
