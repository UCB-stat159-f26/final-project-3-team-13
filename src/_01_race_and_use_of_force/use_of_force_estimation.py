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
    """
    Calculate force-level counts and percentages for each reason.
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
    """
    Calculate Level 3–4 rates overall and within each known reason.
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
    """
    Calculate the proportion of pairs within each recorded race
    associated with the reason 'Reported as Armed'.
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