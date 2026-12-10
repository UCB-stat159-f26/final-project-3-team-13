from pathlib import Path

import pandas as pd


LEVEL_CODES = ["Level 1", "Level 2", "Level 3", "Level 4"]

REASON = "Use of Force Reason"
LEVEL = "Use of Force Level"
FORCE_ID = "Use of Force Number"
SUBJECT_ID = "Subject_Incident Number"
INCIDENT_ID = "Incident Number"
RACE = "Race"

UNKNOWN_LABELS = {
    "", "unknown", "none", "not reported", "not specified", "n/a"
}


def known_values(series):
    """Identify entries with a known analytical value.

    parameters:
    series : pandas.Series
        Values to check for missing entries, blanks, and labels in
        UNKNOWN_LABELS. Text comparisons ignore case and outer whitespace.

    Returns:
    pandas.Series
        Boolean mask with the input index, true for each known value.
    """
    return (
        series.notna()
        & ~series.astype("string").str.strip().str.casefold().isin(
            UNKNOWN_LABELS
        )
    )


def deduplicate_records(df, keys, value_columns):
    """Keep one record per complete key with consistent analytical values.

    parameters:
    df : pandas.DataFrame
        Source rows containing the key and value columns.
    keys : list of str
        Columns that together identify one observation.
    value_columns : list of str
        Fields that must agree across all rows sharing a key.

    Returns:
    records : pandas.DataFrame
        First matching row for each complete, consistent key, with all
        source columns preserved. All rows for conflicting keys are excluded.
    conflict_count : int
        Number of distinct complete keys with conflicting values.
    """
    records = df.dropna(subset=keys)

    records = records.drop_duplicates(
        subset=keys + value_columns
    )

    conflicts = records.duplicated(
        subset=keys,
        keep=False
    )

    conflict_count = (
        records.loc[conflicts, keys]
        .drop_duplicates()
        .shape[0]
    )

    return records.loc[~conflicts].copy(), conflict_count


def clean_force_data(df):
    """Build use-level and subject-use datasets for classified force in Berkeley.

    parameters:
    df : pandas.DataFrame
        Source records with City, Incident Number, Use of Force Number,
        Subject_Incident Number, Use of Force Reason, Use of Force Level,
        and Race.

    Returns:
    uses_with_reason : pandas.DataFrame
        One row per force ID with a consistent classified level and known reason.
    known_race : pandas.DataFrame
        One row per consistent force ID and subject ID pair with known race.
        Reasons may be unknown. The upper_level flag marks Levels 3 and 4.
    audit : pandas.DataFrame
        Stage and Count columns recording eligibility at each cleaning step.
    checks : pandas.DataFrame
        Check and Count columns reporting distinct source IDs, missing IDs,
        conflicting keys, and exclusions for unknown or missing race.

    Raises:
    ValueError
        If no Berkeley record has a force level from Level 1 through Level 4.
    """

    raw = df.copy()

    # Standardize text fields.
    for column in ["City", REASON, LEVEL, RACE]:
        raw[column] = (
            raw[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Standardize identifiers.
    for column in [INCIDENT_ID, FORCE_ID, SUBJECT_ID]:
        raw[column] = (
            raw[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Restrict to Berkeley.
    berkeley = raw.loc[
        raw["City"].str.casefold().eq("berkeley").fillna(False)
    ].copy()

    # Restrict to classified force levels.
    classified = berkeley.loc[
        berkeley[LEVEL].isin(LEVEL_CODES)
    ].copy()

    if classified.empty:
        raise ValueError("No classified Berkeley records found.")

    # One observation per use of force.
    uses, force_conflicts = deduplicate_records(
        classified,
        keys=[FORCE_ID],
        value_columns=[REASON, LEVEL]
    )

    uses_with_reason = uses.loc[
        known_values(uses[REASON])
    ].copy()

    # One observation per subject-use pair.
    pairs, pair_conflicts = deduplicate_records(
        classified,
        keys=[FORCE_ID, SUBJECT_ID],
        value_columns=[REASON, LEVEL, RACE]
    )

    # Exclude unknown and missing racial classifications.
    known_race = pairs.loc[
        known_values(pairs[RACE])
    ].copy()

    known_race["upper_level"] = known_race[LEVEL].isin(
        ["Level 3", "Level 4"]
    )

    known_race_with_reason = known_race.loc[
        known_values(known_race[REASON])
    ]

    # Cleaning audit.
    audit = pd.DataFrame({
        "Stage": [
            "Source records",
            "Records located in Berkeley",
            "Records with classified force levels",
            "Distinct classified uses",
            "Distinct classified uses with known reason",
            "Distinct classified subject-use pairs",
            "Subject-use pairs with known race",
            "Subject-use pairs with known race and reason"
        ],
        "Count": [
            len(raw),
            len(berkeley),
            len(classified),
            len(uses),
            len(uses_with_reason),
            len(pairs),
            len(known_race),
            len(known_race_with_reason)
        ]
    })

    checks = pd.DataFrame({
        "Check": [
            "Distinct source incidents",
            "Distinct source subject incident IDs",
            "Classified rows missing force ID",
            "Classified rows missing subject ID",
            "Excluded conflicting force IDs",
            "Excluded conflicting subject-use keys",
            "Pairs excluded for missing or unknown race"
        ],
        "Count": [
            raw[INCIDENT_ID].nunique(),
            raw[SUBJECT_ID].nunique(),
            classified[FORCE_ID].isna().sum(),
            classified[SUBJECT_ID].isna().sum(),
            force_conflicts,
            pair_conflicts,
            len(pairs) - len(known_race)
        ]
    })

    return uses_with_reason, known_race, audit, checks


def summarize_date_coverage(df, date_column):
    """Summarize the range and completeness of a date field.

    parameters:
    df : pandas.DataFrame
        Source records containing the date field.
    date_column : str
        Name of the column to parse as dates.

    Returns:
    pandas.DataFrame
        One row with the earliest and latest valid timestamps, the number
        of valid dates, and the combined count of missing or invalid dates.
        Both timestamps are NaT when there are no valid dates.
    """

    dates = pd.to_datetime(
        df[date_column],
        errors="coerce"
    )

    return pd.DataFrame({
        "First recorded date": [dates.min()],
        "Last recorded date": [dates.max()],
        "Valid dates": [dates.notna().sum()],
        "Missing or invalid dates": [dates.isna().sum()]
    })


def save_cleaning_tables(audit, checks, table_dir):
    """Write the use-of-force cleaning audit and quality checks.

    parameters:
    audit : pandas.DataFrame
        Counts by cleaning stage.
    checks : pandas.DataFrame
        Counts for each data quality check.
    table_dir : str or pathlib.Path
        Directory for the exported CSV files.

    Returns:
    None
        Writes the 01_ tables to disk.
    """
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    audit.to_csv(table_dir / "01_force_cleaning_data.csv", index=False)
    checks.to_csv(table_dir / "01_force_data_checks.csv", index=False)
