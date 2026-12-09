"""Select Berkeley vehicle person-stop records and summarize the cleaning."""

import pandas as pd


VIOLATIONS = (
    "Moving violation",
    "Equipment violation",
    "Non-moving violation including registration",
)
SEARCH_ACTION = "Search of person was conducted"
STOP_KEY = ["LEA_Record_ID", "PersonNum"]


def clean_stop_data(raw_stops):
    """Select eligible Berkeley vehicle person-stop records.

    Input Parameters:
    raw_stops : pandas.DataFrame
        Original stop records with source columns, including the stop and person
        identifiers, date, city, stop type, violation type, perceived group, and
        non-force actions.

    Returns:
    cleaned_stops : pandas.DataFrame
        One row per eligible person-stop with the original identifiers, parsed
        date, source violation and group labels, and Boolean searched_person.
    audit_inputs : dict
        Filter stages, parsed dates, and flags for summarize_cleaning.

    Outputs saved to disk: None
    """
    raw_stops = raw_stops.reset_index(drop=True)
    dates = pd.to_datetime(raw_stops["StopDate"], format="%m/%d/%Y", errors="coerce")
    ethnicity = raw_stops["PerceivedEthnicity"].astype("string")
    group_missing = ethnicity.fillna("").str.strip().eq("")
    actions = raw_stops["NonForceActionsTaken"].astype("string").fillna("")
    action_missing = actions.str.replace("|", "", regex=False).str.strip().eq("")

    # match the completed search action as an exact token and keep unknown outcomes missing
    action_tokens = actions.str.split("|", regex=False).explode().str.strip()
    searched = action_tokens.eq(SEARCH_ACTION).groupby(level=0, sort=False).any()
    searched = searched.astype("boolean").mask(action_missing)

    valid_keys = raw_stops[STOP_KEY].astype("string").fillna("").apply(
        lambda column: column.str.strip().ne("")
    ).all(axis=1)
    keyed = raw_stops.loc[valid_keys]
    distinct_rows = keyed.drop_duplicates()

    # remove every version of a conflicting key so no arbitrary row supplies the outcome
    conflicting = distinct_rows.duplicated(STOP_KEY, keep=False)
    unique_people = distinct_rows.loc[~conflicting]
    berkeley = unique_people.loc[unique_people["City"].eq("BERKELEY")]
    vehicle = berkeley.loc[berkeley["TypeOfStopDesc"].eq("Vehicular Stop")]
    known_group = vehicle.loc[~group_missing.loc[vehicle.index]]
    eligible = known_group.loc[~action_missing.loc[known_group.index]]

    cleaned_stops = eligible[STOP_KEY + ["TrafficViolationType", "PerceivedEthnicity"]].copy()
    cleaned_stops["StopDate"] = dates.loc[eligible.index]
    cleaned_stops["searched_person"] = searched.loc[eligible.index].astype(bool)
    cleaned_stops = cleaned_stops.reset_index(drop=True)

    stages = {
        "Source records": raw_stops,
        "Complete person-stop key": keyed,
        "After removing exact copies": distinct_rows,
        "After excluding conflicting keys": unique_people,
        "Berkeley": berkeley,
        "Vehicular stop": vehicle,
        "Recorded perceived group": known_group,
        "Known action list (overall analysis)": eligible,
    }
    return cleaned_stops, {
        "stages": stages,
        "dates": dates,
        "searched": searched,
        "group_missing": group_missing,
        "action_missing": action_missing,
        "conflicting": conflicting,
    }


def summarize_cleaning(cleaned_stops, audit_inputs):
    """Summarize filtering, source data checks, and date coverage.

    Input Parameters:
    cleaned_stops : pandas.DataFrame
        Eligible person-stop records returned by clean_stop_data.
    audit_inputs : dict
        Filter stages and flags from the same call to clean_stop_data.

    Returns:
    dict[str, pandas.DataFrame]
        Filter counts, violation-breakdown counts, data checks, and date coverage.

    Outputs saved to disk: None
    """
    stages = audit_inputs["stages"]
    keyed = stages["Complete person-stop key"]
    distinct_rows = stages["After removing exact copies"]
    vehicle = stages["Vehicular stop"]
    dates = audit_inputs["dates"]
    group_missing = audit_inputs["group_missing"]
    action_missing = audit_inputs["action_missing"]
    conflicting = audit_inputs["conflicting"]
    duplicate_rows = keyed.duplicated(STOP_KEY, keep=False)

    in_breakdown = cleaned_stops["TrafficViolationType"].isin(VIOLATIONS)
    contribution = pd.DataFrame({
        "Scope": ["All eligible vehicle records", "Included in the violation breakdown",
                  "Outside the violation breakdown"],
        "Person-stop records": [len(cleaned_stops), in_breakdown.sum(), (~in_breakdown).sum()],
        "Recorded person searches": [
            cleaned_stops["searched_person"].sum(),
            cleaned_stops.loc[in_breakdown, "searched_person"].sum(),
            cleaned_stops.loc[~in_breakdown, "searched_person"].sum(),
        ],
    })

    counts = pd.DataFrame(
        [(stage, len(rows), rows["LEA_Record_ID"].replace("", pd.NA).nunique())
         for stage, rows in stages.items()],
        columns=["Stage", "Person-stop records", "Distinct stops"],
    )
    record_counts = counts["Person-stop records"]
    excluded = record_counts.shift(fill_value=record_counts.iloc[0]) - record_counts
    counts["Person-stop records excluded at this step"] = excluded

    data_checks = pd.Series({
        "Source records with the completed person-search action": audit_inputs["searched"].sum(),
        "Person-stop records with an incomplete key": len(stages["Source records"]) - len(keyed),
        "Repeated complete person-stop keys": keyed.loc[duplicate_rows, STOP_KEY].drop_duplicates().shape[0],
        "Exact copies removed": len(keyed) - len(distinct_rows),
        "Conflicting keys excluded": distinct_rows.loc[conflicting, STOP_KEY].drop_duplicates().shape[0],
        "Person-stop records excluded for conflicting keys": conflicting.sum(),
        "Distinct stops with multiple included people": cleaned_stops["LEA_Record_ID"].value_counts().gt(1).sum(),
        "Source records with blank perceived group": group_missing.sum(),
        "Berkeley vehicle records with blank perceived group": group_missing.loc[vehicle.index].sum(),
        "Source records with unknown action list": action_missing.sum(),
        "Berkeley vehicle records with unknown action list": action_missing.loc[vehicle.index].sum(),
        "Source records with missing or unparseable date": dates.isna().sum(),
    }, name="Count").rename_axis("Check").reset_index()

    coverage = []
    for scope, date_series in [("Source records", dates), ("Included records", cleaned_stops["StopDate"])]:
        for year, year_dates in date_series.groupby(date_series.dt.year):
            year = int(year)
            first, last = year_dates.min(), year_dates.max()
            coverage.append((scope, year, first.date(), last.date(), len(year_dates)))
    coverage = pd.DataFrame(
        coverage, columns=["Scope", "Year", "First record", "Last record", "Person-stop records"]
    )
    return {
        "filter_counts": counts, "breakdown_counts": contribution,
        "checks": data_checks, "coverage": coverage,
    }