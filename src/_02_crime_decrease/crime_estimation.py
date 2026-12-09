import pandas as pd


def summarize_monthly_crime(cases):
    """
    Calculate monthly case counts from January 2016
    through June 2026 and compare the first six months
    of 2025 and 2026.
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
    """
    Calculate changes in recorded cases by incident type
    between January–June 2025 and January–June 2026.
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
    """
    Calculate January–June case counts by ZIP code
    for a selected incident type in 2024, 2025, and 2026.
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