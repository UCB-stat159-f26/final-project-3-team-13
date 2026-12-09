"""Calculate observed person-search rates for the descriptive analysis."""

import pandas as pd

from .stop_search_cleaning import VIOLATIONS


ALL_VEHICLE_STOPS = "All Berkeley vehicle stops"
RATE_PANELS = (ALL_VEHICLE_STOPS, *VIOLATIONS)
SOURCE_GROUPS = (
    "Asian",
    "Black/African American",
    "Hispanic/Latine(x)",
    "Middle Eastern or South Asian",
    "Multiracial",
    "Native American",
    "Pacific Islander",
    "White",
)


def summarize_search_rates(cleaned_stops):
    """Calculate observed rates overall and for each recorded traffic category.

    Input Parameters:
    cleaned_stops : pandas.DataFrame
        Eligible Berkeley vehicle records with TrafficViolationType,
        PerceivedEthnicity, and Boolean searched_person.

    Returns:
    pandas.DataFrame
        One row per group and analysis category, with search counts,
        denominators, rates in percent, and small-cell and zero-search flags.
        TrafficViolationType identifies either the overall analysis or a recorded
        category. A cell without eligible records has an undefined rate.

    Outputs saved to disk: None
    """
    group_column = "PerceivedEthnicity"
    violation_column = "TrafficViolationType"
    groups = sorted(set(SOURCE_GROUPS) | set(cleaned_stops[group_column]))
    overall = cleaned_stops.assign(TrafficViolationType=ALL_VEHICLE_STOPS)
    breakdown = cleaned_stops.loc[cleaned_stops[violation_column].isin(VIOLATIONS)]
    cells = pd.MultiIndex.from_product([RATE_PANELS, groups], names=[violation_column, group_column])
    rates = (
        pd.concat([overall, breakdown], ignore_index=True)
        .groupby([violation_column, group_column])["searched_person"]
        .agg(searched="sum", eligible="size")
        .reindex(cells, fill_value=0)
        .reset_index()
    )
    has_records = rates["eligible"] > 0
    rates["rate_pct"] = 100 * rates["searched"] / rates["eligible"].where(has_records)
    rates["sparse_cell"] = rates["eligible"].between(1, 29)
    rates["zero_search_cell"] = has_records & rates["searched"].eq(0)
    return rates