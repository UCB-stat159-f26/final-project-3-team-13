"""Plot person-search rates overall and by violation type."""

from pathlib import Path
from textwrap import fill

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from .stop_search_cleaning import VIOLATIONS
from .stop_search_estimation import ALL_VEHICLE_STOPS, RATE_PANELS


VIOLATION_LABELS = {
    ALL_VEHICLE_STOPS: ALL_VEHICLE_STOPS,
    VIOLATIONS[0]: "Moving",
    VIOLATIONS[1]: "Equipment",
    VIOLATIONS[2]: "Non-moving (incl. registration)",
}
VIOLATION_COLORS = {
    ALL_VEHICLE_STOPS: "blue",
    VIOLATIONS[0]: "red",
    VIOLATIONS[1]: "yellow",
    VIOLATIONS[2]: "green",
}
HIGHLIGHT_GROUPS = ("Black/African American", "White")
HIGHLIGHT_COLORS = {
    ALL_VEHICLE_STOPS: "darkblue",
    VIOLATIONS[0]: "darkred",
    VIOLATIONS[1]: "olive",
    VIOLATIONS[2]: "darkgreen",
}


def format_overall_search_caption(rate_table):
    """Describe the two highlighted overall search rates for the figure.

    Input Parameters:
    rate_table : pandas.DataFrame
        Observed rates with TrafficViolationType, PerceivedEthnicity, and rate_pct.

    Returns:
    str: Caption based on the overall rates, or an empty string if either rate
        is unavailable.

    Outputs saved to disk: None
    """
    overall = rate_table.loc[rate_table["TrafficViolationType"].eq(ALL_VEHICLE_STOPS)]
    overall = overall.set_index("PerceivedEthnicity")["rate_pct"]
    black_rate, white_rate = overall.reindex(HIGHLIGHT_GROUPS)
    if pd.isna(black_rate) or pd.isna(white_rate):
        return ""

    caption = (
        f"A person search was recorded in {black_rate:.2f}% of eligible person-stop records "
        f"for people perceived as Black/African American and {white_rate:.2f}% for people "
        "perceived as White."
    )
    if white_rate > 0:
        caption += (
            f" The recorded rate was about {black_rate / white_rate:.2g} times as high "
            "for the Black/African American group."
        )
    return caption


def plot_search_rates(rate_table, *, save_path=None):
    """Plot observed person-search rates and denominators overall and by violation type.

    Input Parameters:
    rate_table : pandas.DataFrame
        Tidy estimates with TrafficViolationType, PerceivedEthnicity, eligible,
        rate_pct, and zero_search_cell as returned by summarize_search_rates.
    save_path : str, pathlib.Path, or None, optional
        Path relative to the caller's working directory. The extension sets the
        figure format and parent directories are created if needed.

    Returns:
    matplotlib.figure.Figure
        Figure with four panels sharing a percentage scale, with the overall panel first.

    Outputs saved to disk:
    Saves the figure with its embedded caption if save_path is supplied.
    """
    groups = sorted(rate_table["PerceivedEthnicity"].unique())
    positions = np.arange(len(groups))
    fig, grid = plt.subplots(2, 2, figsize=(12.5, 8), sharex=True, sharey=True,
                             layout="constrained")
    axes = grid.ravel()
    largest_rate = rate_table["rate_pct"].fillna(0).max()
    for ax, violation in zip(axes, RATE_PANELS):
        rows = rate_table.loc[rate_table["TrafficViolationType"].eq(violation)]
        rows = rows.set_index("PerceivedEthnicity").reindex(groups)
        available = rows["rate_pct"].notna()
        hollow = available & rows["zero_search_cell"]
        solid = available & ~hollow
        color = VIOLATION_COLORS[violation]
        accent = HIGHLIGHT_COLORS[violation]
        edge = accent if violation == VIOLATIONS[1] else color
        highlight = available & rows.index.isin(HIGHLIGHT_GROUPS)

        for mask, face, outline, size, width in (
            (solid & ~highlight, color, edge, 34, 0.8),
            (hollow & ~highlight, "none", edge, 40, 1.5),
            (solid & highlight, accent, "white", 75, 0.8),
            (hollow & highlight, "none", accent, 75, 1.8),
        ):
            ax.scatter(rows.loc[mask, "rate_pct"], positions[mask], facecolors=face,
                       edgecolors=outline, linewidths=width, s=size, zorder=3)
        for rate, pos in zip(rows.loc[highlight, "rate_pct"], positions[highlight]):
            ax.annotate(f"{rate:.2f}%", (rate, pos), xytext=(9, 0),
                        textcoords="offset points", va="center", fontsize=9,
                        fontweight="bold", color=accent)
        for pos, count in enumerate(rows["eligible"]):
            label = f"n = {count:,}" if count else "No eligible records"
            ax.text(0.98, pos, label, transform=ax.get_yaxis_transform(),
                    ha="right", va="center", fontsize=8.5, color="black",
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
        ax.set(title=VIOLATION_LABELS[violation], yticks=positions, yticklabels=groups)
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
        ax.grid(axis="x", color="grey")
        ax.tick_params(axis="x", labelbottom=True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set(xlim=(-0.50, max(1, largest_rate * 1.40)),
                ylim=(len(groups) - 0.5, -0.5))
    fig.suptitle("Recorded person-search rates overall and by violation type", fontsize=15, weight="bold")
    xlabel = "Share of eligible person-stop records with a recorded search"
    caption = format_overall_search_caption(rate_table)
    footer = f"{xlabel}\n\n{fill(caption, width=113)}" if caption else xlabel
    fig.supxlabel(footer, fontsize=11)
    if save_path is not None:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig