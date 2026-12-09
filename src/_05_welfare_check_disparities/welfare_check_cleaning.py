"""Prepare person-level welfare check records and summarize eligibility."""
import pandas as pd

OUTCOMES = {
    "Arrest": "Custodial arrest",
    "PsychiatricHold": "Psychiatric hold",
    "NoAction": r"(?:^|\|)\s*No action\s*(?:\||$)",
    "Warning": "warning",
    "Transport": "Noncriminal transport|caretaking transport",
    "Citation": "Citation for infraction|In-field cite and release",
}

def clean_welfare_checks(raw_stops):
    """Select welfare checks and prepare recorded outcomes and duration.

    Input Parameters:
    raw_stops : pandas.DataFrame
        Source stop records with person-stop IDs, welfare flag, city,
        demographics, duration and recorded outcomes.

    Returns:
    pandas.DataFrame, pandas.DataFrame
        Eligible person-stop records and a sequential filtering audit.

    Outputs saved to disk: None
    """
    rows = raw_stops.copy()
    key = ["LEA_Record_ID", "PersonNum"]
    audit = []
    def record(stage, data):
        audit.append((stage, len(data), data["LEA_Record_ID"].nunique()))
    record("Source records", rows)
    valid = rows[key].astype("string").fillna("").apply(lambda s: s.str.strip().ne("")).all(axis=1)
    rows = rows.loc[valid].drop_duplicates()
    record("Complete keys, exact copies removed", rows)
    rows = rows.loc[~rows.duplicated(key, keep=False)]
    record("Nonconflicting person-stop keys", rows)
    rows = rows.loc[rows["City"].eq("BERKELEY")]
    record("Recorded Berkeley", rows)
    welfare = rows.loc[rows["WelfareWellnessCheck"].eq("Y")].copy()
    record("Welfare checks", welfare)
    outcomes = welfare["ResultOfStop"].astype("string").str.strip()
    outcomes = outcomes.mask(outcomes.str.replace("|", "", regex=False).str.strip().eq(""))
    for column, pattern in OUTCOMES.items():
        welfare[column] = outcomes.str.contains(pattern, case=False, regex=True)
    disability = welfare["PerceivedDisability"].astype("string").str.strip()
    # A missing label means no disability recorded, not confirmed absence.
    welfare["DisabilityRecorded"] = disability.fillna("").ne("")
    welfare["StopDuration"] = pd.to_numeric(welfare["StopDuration"], errors="coerce")
    welfare["StopDuration"] = welfare["StopDuration"].where(welfare["StopDuration"].ge(0))
    welfare["StopDate"] = pd.to_datetime(welfare["StopDate"], format="%m/%d/%Y", errors="coerce")
    return welfare, pd.DataFrame(audit, columns=["Stage", "Person-stop records", "Distinct stops"])
