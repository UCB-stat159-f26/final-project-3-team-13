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
    """Identify nonmissing and nonunknown values."""
    return (
        series.notna()
        & ~series.astype("string").str.strip().str.casefold().isin(
            UNKNOWN_LABELS
        )
    )


def deduplicate_records(df, keys, value_columns):
    """
    Count identical analytical records once and exclude keys
    associated with conflicting analytical values.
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
    """Clean the source data and construct both units of analysis."""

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
    """Report the observed start and end dates."""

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