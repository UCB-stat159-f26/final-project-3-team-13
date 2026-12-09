"""Clean and align Berkeley dispatch and stop records for weekly comparison"""

import pandas as pd


UNKNOWN_CALL_TYPE = "Unknown (blank call type)"


def clean_calls(raw_calls):
    """Check call IDs and convert dispatch timestamps to Berkeley dates.

    Input Parameters:
    raw_calls : pandas.DataFrame
        calls_for_service dataset with Incident_Number, CreateDatetime, Call_Type, Source,
        and City as strings.

    Returns:
    pandas.DataFrame: One row per Berkeley incident across all call sources,
        with a local date or a missing date when the timestamp is blank.

    Outputs saved to disk: None
    """
    calls = raw_calls[["Incident_Number", "CreateDatetime", "Call_Type", "Source", "City"]].copy()
    calls["Incident_Number"] = calls["Incident_Number"].str.strip()
    if calls["Incident_Number"].isna().any() or calls["Incident_Number"].eq("").any():
        raise ValueError("The calls_for_service dataset contains missing incident IDs.")

    calls["Call_Type"] = calls["Call_Type"].str.strip().replace("", UNKNOWN_CALL_TYPE)
    calls["Call_Type"] = calls["Call_Type"].fillna(UNKNOWN_CALL_TYPE)
    timestamps = calls.pop("CreateDatetime").str.strip().replace("", pd.NA)
    calls["timestamp"] = pd.to_datetime(timestamps, format="%Y/%m/%d %H:%M:%S%z", utc=True)

    # check repeated IDs before filtering so conflicts across sources or cities are visible
    calls = calls.drop_duplicates()
    if calls["Incident_Number"].duplicated().any():
        raise ValueError("An incident ID has conflicting timestamps, call types, sources, or cities.")

    calls["date"] = (
        calls.pop("timestamp").dt.tz_convert("America/Los_Angeles").dt.tz_localize(None).dt.normalize()
    )
    return calls.loc[calls["City"].eq("BERKELEY")].copy()


def clean_stops(raw_stops):
    """Collapse consistent person rows to one record per Berkeley stop.

    Input Parameters:
    raw_stops : pandas.DataFrame
        stop_data dataset with LEA_Record_ID, StopDate, City, and CallForService
        as strings.

    Returns:
    pandas.DataFrame: One row per Berkeley stop with its recorded calendar
        date and call-for-service flag.

    Outputs saved to disk: None
    """
    stops = raw_stops[["LEA_Record_ID", "StopDate", "City", "CallForService"]].copy()
    stops["LEA_Record_ID"] = stops["LEA_Record_ID"].str.strip()
    if stops["LEA_Record_ID"].isna().any() or stops["LEA_Record_ID"].eq("").any():
        raise ValueError("The stop_data dataset contains missing stop IDs.")

    stops["date"] = pd.to_datetime(stops.pop("StopDate"), format="%m/%d/%Y")
    if stops["date"].isna().any() or not stops["CallForService"].isin(["Y", "N"]).all():
        raise ValueError("A stop is missing a date or has an unrecognized call-for-service flag.")

    # person-level fields can vary within a stop without changing its weekly count
    stops = stops.drop_duplicates()
    if stops["LEA_Record_ID"].duplicated().any():
        raise ValueError("A stop ID has conflicting dates, cities, or call-for-service flags.")

    return stops.loc[stops["City"].eq("BERKELEY")].copy()


def build_weekly_counts(berkeley_calls, berkeley_stops):
    """Align separately counted 911 incidents and call-related stops by week.

    Input Parameters:
    berkeley_calls : pandas.DataFrame
        One row per Berkeley incident with its local date, source, and call type.
    berkeley_stops : pandas.DataFrame
        One row per Berkeley stop with its recorded date and call-for-service flag.

    Returns:
    pandas.DataFrame: One row per calendar week and call type, with call and
        stop counts and coverage flags for both datasets. An uncovered source
        has a missing count for that week.

    Outputs saved to disk: None
    """
    call_dates = berkeley_calls["date"].dropna()
    stop_dates = berkeley_stops["date"]
    if call_dates.empty or stop_dates.empty:
        raise ValueError("Both datasets need dated Berkeley records to establish shared weeks.")

    first_date = max(call_dates.min(), stop_dates.min())
    last_date = min(call_dates.max(), stop_dates.max())
    mondays = pd.date_range(first_date, last_date - pd.Timedelta(days=6), freq="W-MON")
    if mondays.empty:
        raise ValueError("The Berkeley datasets have no full weeks in common.")

    calendar = pd.DataFrame({"week_start": mondays})
    calendar["week_end"] = calendar["week_start"] + pd.Timedelta(days=6)
    shared_days = pd.date_range(mondays[0], calendar["week_end"].iloc[-1], freq="D")

    # use daily records from the full datasets to check coverage before counting eligible events
    for dates, column in [(call_dates, "calls_covered"), (stop_dates, "stops_covered")]:
        missing_days = shared_days.difference(dates)
        gap_weeks = missing_days - pd.to_timedelta(missing_days.day_of_week, unit="D")
        calendar[column] = ~calendar["week_start"].isin(gap_weeks)

    calls = berkeley_calls.loc[
        berkeley_calls["Source"].eq("911 Call") & berkeley_calls["date"].isin(shared_days)
    ].copy()
    stops = berkeley_stops.loc[
        berkeley_stops["CallForService"].eq("Y") & berkeley_stops["date"].isin(shared_days)
    ].copy()
    for records in (calls, stops):
        records["week_start"] = records["date"] - pd.to_timedelta(
            records["date"].dt.day_of_week, unit="D"
        )

    call_counts = (
        calls.groupby(["week_start", "Call_Type"]).size().rename("calls_911")
        .reset_index().rename(columns={"Call_Type": "call_type"})
    )
    stop_counts = stops.groupby("week_start").size().rename("call_related_stops").reset_index()

    # pair each call type with the same separately counted stop total for the week
    call_types = pd.DataFrame({"call_type": sorted(calls["Call_Type"].unique())})
    weekly_counts = (
        calendar.merge(call_types, how="cross")
        .merge(call_counts, on=["week_start", "call_type"], how="left", validate="one_to_one")
        .merge(stop_counts, on="week_start", how="left", validate="many_to_one")
    )

    # distinguish zeros in covered weeks from missing counts in weeks with a coverage gap
    for count, covered in [("calls_911", "calls_covered"), ("call_related_stops", "stops_covered")]:
        weekly_counts[count] = weekly_counts[count].fillna(0).where(weekly_counts[covered]).astype("Int64")
    return weekly_counts