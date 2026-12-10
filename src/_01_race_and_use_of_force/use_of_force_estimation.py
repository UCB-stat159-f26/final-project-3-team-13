from pathlib import Path

import pandas as pd

from .use_of_force_cleaning import (
    LEVEL_CODES,
    REASON,
    LEVEL,
    RACE,
    known_values
)


SELECTED_REASONS = [
    "Resisting Arrest",
    "Assault on Officer",
    "Reported as Armed"
]

RATE_PANELS = ["All reported reasons"] + SELECTED_REASONS


def summarize_force_levels(uses):
    """Count classified uses and calculate their percentage within each reason.

    parameters:
    uses : pandas.DataFrame
        One row per eligible use with Use of Force Reason and Use of Force
        Level, as returned by clean_force_data.

    Returns:
    pandas.DataFrame
        Table indexed by reason and sorted by descending Total. Each of the
        four levels has a count and a percentage of that reason's total.
    """

    counts = pd.crosstab(
        uses[REASON],
        uses[LEVEL]
    ).reindex(
        columns=LEVEL_CODES,
        fill_value=0
    )

    totals = counts.sum(axis=1)

    counts = counts.loc[
        totals.sort_values(ascending=False).index
    ]

    totals = counts.sum(axis=1)

    shares = counts.div(totals, axis=0) * 100

    table = counts.copy()

    table["Total"] = totals

    for level in LEVEL_CODES:
        table[f"{level} (%)"] = shares[level]

    return table


def summarize_upper_force_rates(pairs):
    """Calculate Level 3 or 4 force rates by race, overall and by reason.

    parameters:
    pairs : pandas.DataFrame
        One row per eligible subject-use pair with known Race, Use of Force
        Reason, and a boolean upper_level indicator.

    Returns:
    pandas.DataFrame
        Rows keyed by reason and race, with upper_count, eligible, and
        rate_pct (100 times upper_count divided by eligible). Overall rows
        labeled "All reported reasons" include pairs with unknown reasons.
        Reason-specific rows include only known reasons.
    """

    overall = (
        pairs.groupby(RACE)["upper_level"]
        .agg(
            upper_count="sum",
            eligible="count"
        )
        .reset_index()
    )

    overall[REASON] = "All reported reasons"

    known_reason = pairs.loc[
        known_values(pairs[REASON])
    ]

    by_reason = (
        known_reason.groupby([REASON, RACE])["upper_level"]
        .agg(
            upper_count="sum",
            eligible="count"
        )
        .reset_index()
    )

    summary = pd.concat(
        [overall, by_reason],
        ignore_index=True
    )

    summary["rate_pct"] = (
        summary["upper_count"] / summary["eligible"] * 100
    )

    return summary[
        [REASON, RACE, "upper_count", "eligible", "rate_pct"]
    ]


def summarize_reported_as_armed(pairs):
    """Calculate the share of eligible pairs reported as armed within each race.

    parameters:
    pairs : pandas.DataFrame
        One row per subject-use pair with known Race and a Use of Force
        Reason column. Only pairs with a known reason enter the denominator.

    Returns:
    pandas.DataFrame
        One row per eligible race, sorted by decreasing eligible count.
        armed_count counts the exact reason "Reported as Armed" and rate_pct
        is 100 times armed_count divided by eligible.
    """

    eligible = pairs.loc[
        known_values(pairs[REASON])
    ].copy()

    eligible["reported_as_armed"] = (
        eligible[REASON].eq("Reported as Armed")
    )

    summary = (
        eligible.groupby(RACE)["reported_as_armed"]
        .agg(
            armed_count="sum",
            eligible="count"
        )
        .reset_index()
    )

    summary["rate_pct"] = (
        summary["armed_count"] / summary["eligible"] * 100
    )

    return summary.sort_values(
        "eligible",
        ascending=False
    ).reset_index(drop=True)


def save_force_tables(force_table, rate_table, armed_table, table_dir):
    """Write the three use-of-force summary tables.

    parameters:
    force_table : pandas.DataFrame
        Force counts and percentages indexed by reason.
    rate_table : pandas.DataFrame
        Level 3 and 4 rates by race and reported reason.
    armed_table : pandas.DataFrame
        Reported-as-armed rates by race.
    table_dir : str or pathlib.Path
        Directory for the exported CSV files.

    Returns:
    None
        Writes the 01_ tables to disk.
    """
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    force_table.to_csv(table_dir / "01_force_levels_by_reason.csv", index=True)
    rate_table.to_csv(table_dir / "01_force_levels_by_race.csv", index=False)
    armed_table.to_csv(table_dir / "01_reported_as_armed_by_race.csv", index=False)
