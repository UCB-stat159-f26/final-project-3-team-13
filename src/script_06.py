import pandas as pd

def classify_call_source(
    calls: pd.DataFrame
) -> pd.DataFrame:
    """
    Classify incidents by their recorded initiation source.

    Parameters
    ----------
    calls : pandas.DataFrame
        Calls for service records containing Source.

    Returns
    -------
    pandas.DataFrame
        Copy with an Initiator column containing
        Community, Officer, or Other.
    """
    result = calls.copy()

    result["Initiator"] = "Other"

    result.loc[
        result["Source"].eq("Officer Initiated"),
        "Initiator"
    ] = "Officer"

    result.loc[
        result["Source"].isin([
            "Telephone",
            "911 Call",
            "OnLine"
        ]),
        "Initiator"
    ] = "Community"

    return result


def calculate_alignment_ratio(
    calls: pd.DataFrame,
    area_col: str = "ZIP_Code"
) -> pd.DataFrame:
    """
    Calculate geographic alignment between community
    calls and officer-initiated incidents.

    Parameters
    ----------
    calls : pandas.DataFrame
        Cleaned incidents containing Initiator and
        a geographic column.
    area_col : str, default "ZIP_Code"
        Column used to group incidents geographically.

    Returns
    -------
    pandas.DataFrame
        Geographic incident counts, shares, and
        alignment ratios.

    Raises
    ------
    ValueError
        If either initiation group has no valid records.
    """
    valid = calls.loc[
        calls["Initiator"].isin(["Community", "Officer"])
    ].dropna(subset=[area_col])

    counts = pd.crosstab(
        valid[area_col],
        valid["Initiator"]
    ).reindex(
        columns=["Community", "Officer"],
        fill_value=0
    )

    if (
        counts["Community"].sum() == 0
        or counts["Officer"].sum() == 0
    ):
        raise ValueError(
            "Both initiation groups must have records."
        )

    counts["Total"] = (
        counts["Community"] + counts["Officer"]
    )

    counts["Community_Share"] = (
        counts["Community"] / counts["Community"].sum()
    )

    counts["Officer_Share"] = (
        counts["Officer"] / counts["Officer"].sum()
    )

    counts["Alignment_Ratio"] = (
        counts["Officer_Share"].div(
            counts["Community_Share"].where(
                counts["Community_Share"].ne(0)
            )
        )
    )

    return counts.rename_axis(columns=None)