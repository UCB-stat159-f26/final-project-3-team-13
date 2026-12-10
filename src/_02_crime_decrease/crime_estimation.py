from pathlib import Path

import pandas as pd


def summarize_monthly_crime(cases):
    """Count monthly Berkeley cases and compare January through June across years.

    parameters:
    cases : pandas.DataFrame
        One row per distinct case with a monthly period column named month
        and its corresponding integer year.

    Returns:
    monthly : pandas.Series
        Case counts indexed by month from January 2016 through June 2026.
    comparison : pandas.DataFrame
        Counts indexed by month number 1 through 6 with integer columns
        2025 and 2026.

    Raises:
    ValueError
        If any month in the full analysis period has no records.
    """

    # Define the complete analysis period.
    # July 2026 is excluded because it is incomplete.
    months = pd.period_range(
        "2016-01",
        "2026-06",
        freq="M"
    )

    # Count distinct cases within each month.
    monthly = (
        cases.groupby("month")
        .size()
        .reindex(months)
    )

    # Check for potential gaps in the dataset.
    # Do not automatically interpret missing months
    # as months with zero crime.
    if monthly.isna().any():
        raise ValueError(
            f"Months without records: "
            f"{monthly.index[monthly.isna()].tolist()}"
        )

    # Select January through June of 2025 and 2026.
    recent = cases.loc[
        cases["year"].isin([2025, 2026])
        & cases["month"].dt.month.le(6)
    ]

    # Calculate monthly counts for both years.
    comparison = pd.crosstab(
        recent["month"].dt.month,
        recent["year"]
    ).reindex(
        index=range(1, 7),
        columns=[2025, 2026],
        fill_value=0
    )

    return monthly, comparison


def summarize_incident_changes(cases):
    """Compare January through June case counts by incident type in 2025 and 2026.

    parameters:
    cases : pandas.DataFrame
        One row per case with Incident_Type, monthly period month, and integer
        year. Missing incident types are grouped under "Unknown".

    Returns:
    types : pandas.DataFrame
        Counts indexed by incident type, with integer columns 2025 and 2026
        and a change column equal to the 2026 count minus the 2025 count.
    highlights : pandas.DataFrame
        Up to five decreases and five increases of greatest magnitude, using
        the same columns and sorted by change from lowest to highest.
    """

    # Restrict the analysis to the same six months
    # in each year to reduce seasonal differences.
    recent = cases.loc[
        cases["year"].isin([2025, 2026])
        & cases["month"].dt.month.le(6)
    ]

    # Count cases by incident type and year.
    # Retain missing incident types as Unknown so that
    # all eligible cases contribute to the citywide total.
    types = pd.crosstab(
        recent["Incident_Type"].fillna("Unknown"),
        recent["year"]
    ).reindex(
        columns=[2025, 2026],
        fill_value=0
    )

    # Calculate the absolute change in recorded cases.
    types["change"] = types[2026] - types[2025]

    # Select the five largest decreases.
    decreases = (
        types.loc[types["change"] < 0]
        .nsmallest(5, "change")
    )

    # Select the five largest increases.
    increases = (
        types.loc[types["change"] > 0]
        .nlargest(5, "change")
    )

    # Combine the selected incident types for plotting.
    highlights = pd.concat([
        decreases,
        increases
    ]).sort_values("change")

    return types, highlights


def summarize_zip_counts(cases, focus):
    """Count January through June cases by ZIP for one incident type in 2024-2026.

    parameters:
    cases : pandas.DataFrame
        One row per case with Incident_Type, ZIP_Code, monthly period month,
        and integer year.
    focus : str
        Exact incident type to select. "Unknown" also matches missing types.

    Returns:
    zip_counts : pandas.DataFrame
        Counts indexed by trimmed five-digit ZIP code, with year columns
        2024, 2025, and 2026, sorted by descending 2026 count.
    missing_zip : pandas.Series
        Counts by year for selected cases with missing or malformed ZIP codes
        or the placeholder 00000.
    """

    years = [2024, 2025, 2026]

    # Filter to the selected incident type and time period.
    area = cases.loc[
        cases["year"].isin(years)
        & cases["month"].dt.month.le(6)
        & cases["Incident_Type"].fillna("Unknown").eq(focus)
    ].copy()

    # Standardize ZIP code values.
    zip_codes = (
        area["ZIP_Code"]
        .astype("string")
        .str.strip()
    )

    # Only include five-digit ZIP codes.
    # Exclude the placeholder ZIP code 00000.
    valid_zip = (
        zip_codes.str.fullmatch(r"[0-9]{5}", na=False)
        & zip_codes.ne("00000").fillna(False)
    )

    # Calculate counts for each ZIP code and year.
    zip_counts = pd.crosstab(
        zip_codes[valid_zip],
        area.loc[valid_zip, "year"]
    ).reindex(
        columns=years,
        fill_value=0
    )

    # Sort by the most recent year's case count.
    zip_counts = zip_counts.sort_values(
        2026,
        ascending=False
    )

    # Report missing or unusable ZIP codes separately.
    missing_zip = (
        area.loc[~valid_zip]
        .groupby("year")
        .size()
        .reindex(years, fill_value=0)
    )

    return zip_counts, missing_zip


def save_monthly_comparison(comparison_table, table_dir):
    """Write the January through June comparison of recorded cases.

    parameters:
    comparison_table : pandas.DataFrame
        Counts and changes indexed by month, including the total row.
    table_dir : str or pathlib.Path
        Directory for the exported CSV files.

    Returns:
    None
        Writes the 02_ tables to disk.
    """
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    comparison_table.to_csv(table_dir / "02_crime_monthly_comparison.csv", index=True)


def save_incident_tables(types, zip_counts, table_dir):
    """Write the incident-type changes and the selected type's ZIP counts.

    parameters:
    types : pandas.DataFrame
        Yearly counts and changes indexed by incident type.
    zip_counts : pandas.DataFrame
        Counts for the selected incident type indexed by ZIP code.
    table_dir : str or pathlib.Path
        Directory for the exported CSV files.

    Returns:
    None
        Writes the 02_ tables to disk.
    """
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    types.to_csv(table_dir / "02_crime_incident_type_changes.csv", index=True)
    zip_counts.to_csv(table_dir / "02_crime_zip_comparison.csv", index=True)
