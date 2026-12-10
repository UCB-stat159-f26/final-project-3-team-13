from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.ticker import PercentFormatter

from .use_of_force_cleaning import (
    LEVEL_CODES,
    REASON,
    RACE
)

from .use_of_force_estimation import RATE_PANELS


LEVEL_COLORS = [
    "#b9deea",
    "#42859e",
    "#c15a27",
    "#67234a"
]

POINT_COLOR = "#235d79"


def save_figure(fig, save_path):
    """Save a figure at 150 dpi, creating parent directories as needed.

    parameters:
    fig : matplotlib.figure.Figure
        Figure to write with a tight bounding box.
    save_path : str or pathlib.Path or None
        Output filename. Passing None skips the file write.

    Returns:
    None
        The figure stays open for the caller.
    """

    if save_path is not None:
        save_path = Path(save_path)
        save_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        fig.savefig(
            save_path,
            dpi=150,
            bbox_inches="tight"
        )


def plot_force_levels(force_table, save_path=None):
    """Plot force-level shares for the ten most frequent reasons.

    parameters:
    force_table : pandas.DataFrame
        Output of summarize_force_levels, indexed by reason in descending
        frequency with Total and the four level percentage columns.
    save_path : str or pathlib.Path, optional
        Output filename for saving a copy of the figure.

    Returns:
    matplotlib.figure.Figure
        Stacked horizontal bars showing percentages and reason totals.
    """

    top = force_table.head(10)

    totals = top["Total"]

    shares = top[
        [f"{level} (%)" for level in LEVEL_CODES]
    ].copy()

    shares.columns = LEVEL_CODES

    fig, ax = plt.subplots(
        figsize=(10, 6),
        layout="constrained"
    )

    shares.plot.barh(
        stacked=True,
        color=LEVEL_COLORS,
        ax=ax,
        width=0.68
    )

    ax.invert_yaxis()

    ax.set_yticks(
        range(len(top)),
        [
            f"{name} (n={totals[name]:,})"
            for name in top.index
        ]
    )

    # Highlight the proportion of Level 2 force
    # in the two armed-related reasons.
    highlighted_reasons = [
        "Reported as Armed",
        "Perceived as Armed"
    ]

    for name in highlighted_reasons:

        if name not in shares.index:
            continue

        y = shares.index.get_loc(name)

        level_1 = shares.loc[name, "Level 1"]
        level_2 = shares.loc[name, "Level 2"]

        ax.text(
            level_1 + level_2 / 2,
            y,
            f"{level_2:.1f}%",
            color="white",
            weight="bold",
            ha="center",
            va="center"
        )

    ax.set(
        xlim=(0, 100),
        xlabel="Percentage of classified uses within each reason",
        ylabel=""
    )

    ax.xaxis.set_major_formatter(
        PercentFormatter(100)
    )

    ax.set_title(
        "Recorded force levels for the ten most common reasons",
        loc="left",
        weight="bold",
        pad=38
    )

    ax.legend(
        loc="lower left",
        bbox_to_anchor=(0, 1),
        ncol=4,
        frameon=False,
        title=None
    )

    ax.spines[["top", "right"]].set_visible(False)

    save_figure(fig, save_path)

    return fig


def plot_upper_force_rates(rate_table, save_path=None):
    """Compare overall and reason-specific upper-level force rates by race.

    parameters:
    rate_table : pandas.DataFrame
        Output of summarize_upper_force_rates with Race, Use of Force Reason,
        eligible, upper_count, and rate_pct. Overall rows define the races
        displayed in each panel.
    save_path : str or pathlib.Path, optional
        Output filename for saving a copy of the figure.

    Returns:
    matplotlib.figure.Figure
        Four panels on a shared percentage scale with count labels.
    """

    overall = rate_table.loc[
        rate_table[REASON].eq("All reported reasons")
    ]

    races = (
        overall.sort_values(
            "eligible",
            ascending=False
        )[RACE].tolist()
    )

    selected = rate_table.loc[
        rate_table[REASON].isin(RATE_PANELS)
    ]

    max_rate = selected["rate_pct"].max()

    limit = max(
        10,
        10 * np.ceil(max_rate / 10)
    )

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(13, 9),
        sharex=True,
        sharey=True
    )

    for ax, name in zip(axes.flat, RATE_PANELS):

        group = (
            selected.loc[selected[REASON].eq(name)]
            .set_index(RACE)
            .reindex(races)
        )

        for y, race in enumerate(races):

            row = group.loc[race]

            if pd.isna(row["eligible"]):
                ax.text(
                    0,
                    y,
                    "No records",
                    va="center",
                    color="gray",
                    fontsize=8
                )
                continue

            rate = row["rate_pct"]
            n = int(row["eligible"])
            count = int(row["upper_count"])

            # Open dots indicate small samples or zero counts.
            facecolor = (
                "white"
                if n < 20 or count == 0
                else POINT_COLOR
            )

            ax.scatter(
                rate,
                y,
                facecolors=facecolor,
                edgecolors=POINT_COLOR,
                zorder=3
            )

            ax.annotate(
                f"{count:,}/{n:,}",
                (rate, y),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=8
            )

        ax.set_title(
            name,
            loc="left",
            fontsize=12,
            weight="bold"
        )

        ax.set_xlim(
            -limit * 0.03,
            limit * 1.28
        )

        ax.set_xticks(
            np.linspace(0, limit, 5)
        )

        ax.xaxis.set_major_formatter(
            PercentFormatter(100, decimals=1)
        )

        ax.set_yticks(
            range(len(races)),
            races
        )

        ax.set_ylim(len(races) - 0.5, -0.5)

        ax.grid(
            axis="x",
            alpha=0.2
        )

        ax.spines[
            ["top", "right", "left"]
        ].set_visible(False)

    fig.suptitle(
        "Recorded Level 3–4 force rates by race and reason",
        x=0.05,
        ha="left",
        weight="bold",
        fontsize=16
    )

    fig.text(
        0.05,
        0.92,
        "Labels show Level 3–4 subject-use pairs / eligible pairs."
    )

    fig.text(
        0.05,
        0.025,
        "Open dots indicate fewer than 20 eligible pairs or zero "
        "recorded Level 3–4 pairs.",
        fontsize=9
    )

    fig.subplots_adjust(
        left=0.17,
        right=0.96,
        top=0.85,
        bottom=0.1,
        wspace=0.15,
        hspace=0.35
    )

    save_figure(fig, save_path)

    return fig

def plot_reported_as_armed(armed_table, save_path=None):
    """Plot reported-as-armed rates by recorded race.

    parameters:
    armed_table : pandas.DataFrame
        Output of summarize_reported_as_armed with Race, armed_count,
        eligible, and rate_pct.
    save_path : str or pathlib.Path, optional
        Output filename for saving a copy of the figure.

    Returns:
    matplotlib.figure.Figure
        Dot plot ordered by descending rate, with counts and denominators.
    """

    table = armed_table.sort_values(
        "rate_pct",
        ascending=False
    ).reset_index(drop=True)

    fig, ax = plt.subplots(
        figsize=(9, 5.5),
        layout="constrained"
    )

    max_rate = table["rate_pct"].max()

    limit = max(
        10,
        10 * np.ceil(max_rate / 10)
    )

    for y, row in table.iterrows():

        rate = row["rate_pct"]
        count = int(row["armed_count"])
        n = int(row["eligible"])

        ax.scatter(
            rate,
            y,
            facecolors=(
                "white"
                if n < 20 or count == 0
                else POINT_COLOR
            ),
            edgecolors=POINT_COLOR,
            s=50,
            zorder=3
        )

        ax.annotate(
            f"{rate:.1f}% ({count:,}/{n:,})",
            (rate, y),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            fontsize=9
        )

    ax.set_yticks(
        range(len(table)),
        table[RACE]
    )

    ax.invert_yaxis()

    ax.set_xlim(
        -limit * 0.03,
        limit * 1.5
    )

    ax.set_xticks(
        np.linspace(0, limit, 5)
    )

    ax.xaxis.set_major_formatter(
        PercentFormatter(100)
    )

    ax.set_title(
        "Percentage of subject-use pairs reported as armed",
        loc="left",
        weight="bold"
    )

    ax.set_xlabel(
        "Reported as Armed rate within each recorded racial group"
    )

    ax.grid(
        axis="x",
        alpha=0.2
    )

    ax.spines[
        ["top", "right", "left"]
    ].set_visible(False)

    save_figure(fig, save_path)

    return fig