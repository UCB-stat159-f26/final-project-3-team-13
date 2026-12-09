"""Prepare recorded calls and crime cases for geographic comparisons."""
import pandas as pd

COMMUNITY_SOURCES = ("Telephone", "911 Call", "OnLine")

def clean_calls(raw_calls):
    """Classify recorded incident sources and validate incident identifiers.

    Input Parameters:
    raw_calls : pandas.DataFrame
        Dispatch records with Incident_Number, Source, ZIP_Code, CreateDatetime and City.

    Returns:
    tuple: Cleaned incident records and a filtering audit DataFrame.

    Outputs saved to disk: None
    """
    calls = raw_calls[["Incident_Number", "Source", "ZIP_Code", "CreateDatetime", "City"]].copy()
    calls["Incident_Number"] = calls["Incident_Number"].astype("string").str.strip()
    if calls["Incident_Number"].fillna("").eq("").any():
        raise ValueError("Missing incident IDs.")
    calls = calls.drop_duplicates()
    if calls["Incident_Number"].duplicated().any():
        raise ValueError("Conflicting incident IDs.")
    calls["Initiator"] = "Other"
    calls.loc[calls["Source"].eq("Officer Initiated"), "Initiator"] = "Officer"
    calls.loc[calls["Source"].isin(COMMUNITY_SOURCES), "Initiator"] = "Community"
    selected = calls.loc[calls["City"].eq("BERKELEY") & calls["Initiator"].isin(["Officer", "Community"])].copy()
    selected["ZIP_Code"] = pd.to_numeric(selected["ZIP_Code"], errors="coerce").astype("Int64")
    selected["Date"] = pd.to_datetime(selected["CreateDatetime"], utc=True, errors="coerce").dt.tz_convert("America/Los_Angeles").dt.tz_localize(None)
    audit = pd.DataFrame({"Check": ["Source rows", "Distinct incident rows", "Eligible Berkeley incidents", "Missing ZIP", "Missing timestamp"], "Count": [len(raw_calls), len(calls), len(selected), selected["ZIP_Code"].isna().sum(), selected["Date"].isna().sum()]})
    return selected, audit

def clean_crime(raw_crime):
    """Prepare crime case IDs, ZIP codes and local dates.

    Input Parameters:
    raw_crime : pandas.DataFrame
        Crime records with Case_Number, ZIP_Code and Occurred_Datetime.

    Returns:
    pandas.DataFrame: Records with normalized ZIP and local Date columns.

    Outputs saved to disk: None
    """
    crime = raw_crime[["Case_Number", "ZIP_Code", "Occurred_Datetime"]].copy()
    crime["Case_Number"] = crime["Case_Number"].astype("string").str.strip().replace("", pd.NA)
    crime["ZIP_Code"] = pd.to_numeric(crime["ZIP_Code"], errors="coerce").astype("Int64")
    crime["Date"] = pd.to_datetime(crime["Occurred_Datetime"], utc=True, errors="coerce").dt.tz_convert("America/Los_Angeles").dt.tz_localize(None)
    return crime
