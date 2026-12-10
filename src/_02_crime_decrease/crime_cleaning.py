from pathlib import Path

import pandas as pd


def clean_crime_data(raw):
    """Identify distinct Berkeley cases and assign their local occurrence month.

    parameters:
    raw : pandas.DataFrame
        Source records with City, Case_Number, Occurred_Datetime, and
        Incident_Type. Occurrence timestamps are parsed as UTC and
        converted to America/Los_Angeles.

    Returns:
    cases : pandas.DataFrame
        One row per eligible case number, sorted by occurrence time. Includes
        the source fields, local timestamp occurred, monthly period month,
        and integer year.
    audit : pandas.DataFrame
        Stage and Count columns tracking the source rows through the city,
        identifier, date, and distinct-case filters.

    Raises:
    ValueError
        If a Berkeley case number has multiple valid occurrence timestamps
        or inconsistent incident types, including a mix of missing and
        recorded types.
    """

    # Only include cases that occurred in Berkeley.
    berkeley = raw.loc[
        raw["City"].str.strip().str.upper().eq("BERKELEY")
    ].copy()

    # Convert occurrence dates to local Berkeley time.
    # Invalid dates are converted to NaT.
    berkeley["occurred"] = pd.to_datetime(
        berkeley["Occurred_Datetime"],
        utc=True,
        errors="coerce"
    ).dt.tz_convert("America/Los_Angeles")

    # Standardize case identifiers.
    berkeley["Case_Number"] = (
        berkeley["Case_Number"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    # Exclude records without a case number.
    identified = berkeley.dropna(
        subset=["Case_Number"]
    )

    # Check whether records associated with the same case
    # have conflicting occurrence dates or incident types.
    by_case = identified.groupby("Case_Number")

    date_conflicts = (
        by_case["occurred"].nunique().gt(1).sum()
    )

    type_conflicts = (
        by_case["Incident_Type"]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )

    # Conflicting records require investigation before
    # selecting one observation per case.
    if date_conflicts or type_conflicts:
        raise ValueError(
            f"{date_conflicts} cases have conflicting dates "
            f"and {type_conflicts} have conflicting incident types."
        )

    # Remove records without usable occurrence dates.
    dated = identified.dropna(subset=["occurred"])

    # Count each distinct case only once.
    cases = (
        dated.sort_values("occurred")
        .drop_duplicates("Case_Number")
        .copy()
    )

    # Extract the occurrence month and year.
    cases["month"] = (
        cases["occurred"]
        .dt.tz_localize(None)
        .dt.to_period("M")
    )

    cases["year"] = cases["month"].dt.year

    # Summarize the number of records remaining
    # after each cleaning step.
    audit = pd.DataFrame({
        "Stage": [
            "Source records",
            "Records located in Berkeley",
            "Records with a case number",
            "Records with a usable date",
            "Distinct eligible cases"
        ],
        "Count": [
            len(raw),
            len(berkeley),
            len(identified),
            len(dated),
            len(cases)
        ]
    })

    return cases, audit 


def save_cleaning_audit(audit, table_dir):
    """Write the crime case cleaning audit.

    parameters:
    audit : pandas.DataFrame
        Record counts by cleaning stage.
    table_dir : str or pathlib.Path
        Directory for the exported CSV files.

    Returns:
    None
        Writes the 02_ tables to disk.
    """
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    audit.to_csv(table_dir / "02_crime_cleaning_audit.csv", index=False)
