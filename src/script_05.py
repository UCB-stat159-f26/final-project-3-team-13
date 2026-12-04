import pandas as pd


def filter_welfare_checks(
    stops: pd.DataFrame,
    berkeley_only: bool = True
) -> pd.DataFrame:
    """
    Return a copy of person-level welfare check records.

    Parameters
    
    stops : pandas.DataFrame
        Stop records containing WelfareWellnessCheck
        and City.
    berkeley_only : bool, default True
        Restrict records to Berkeley.

    Returns
    
    pandas.DataFrame
        Filtered welfare check records.
    """
    mask = stops["WelfareWellnessCheck"].eq("Y")

    if berkeley_only:
        mask = mask & stops["City"].eq("BERKELEY")

    return stops.loc[mask].copy()


def create_outcome_indicators(
    stops: pd.DataFrame
) -> pd.DataFrame:
    """
    Create Boolean indicators for recorded stop outcomes.

    Parameters

    stops : pandas.DataFrame
        Stop records containing ResultOfStop.

    Returns

    pandas.DataFrame
        Copy of the original data with additional
        Boolean outcome columns. Missing outcomes
        remain missing.
    """
    result = stops.copy()

    outcomes = (
        result["ResultOfStop"]
        .astype("string")
        .str.strip()
    )

    outcomes = outcomes.mask(outcomes.eq(""))

    patterns = {
        "Arrest": "Custodial arrest",
        "PsychiatricHold": "Psychiatric hold",
        "NoAction": r"(?:^|\|)\s*No action\s*(?:\||$)",
        "Warning": "warning",
        "Transport": "Noncriminal transport or caretaking transport",
        "Citation": "Citation for infraction|In-field cite and release"
    }

    for column, pattern in patterns.items():
        result[column] = outcomes.str.contains(
            pattern,
            case=False,
            regex=True
        )

    return result