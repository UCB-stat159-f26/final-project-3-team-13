"""Estimate geographic alignment and crime associations."""
import numpy as np
import pandas as pd
from scipy import stats

def calculate_alignment_ratio(calls, area_col="ZIP_Code"):
    """Calculate geographic shares and their officer/community ratio.

    Input Parameters:
    calls : pandas.DataFrame
        Cleaned incidents with Initiator and geographic column.
    area_col : str
        Column identifying the geographic area.

    Returns:
    pandas.DataFrame: Counts, shares, total and alignment ratio by area.

    Outputs saved to disk: None
    """
    valid = calls.loc[calls["Initiator"].isin(["Community", "Officer"])].dropna(subset=[area_col])
    counts = pd.crosstab(valid[area_col], valid["Initiator"]).reindex(columns=["Community", "Officer"], fill_value=0)
    if counts.sum().eq(0).any():
        raise ValueError("Both initiation groups must have records.")
    counts["Total"] = counts["Community"] + counts["Officer"]
    counts["Community_Share"] = counts["Community"] / counts["Community"].sum()
    counts["Officer_Share"] = counts["Officer"] / counts["Officer"].sum()
    counts["Alignment_Ratio"] = counts["Officer_Share"] / counts["Community_Share"].where(counts["Community_Share"].ne(0))
    return counts.rename_axis(columns=None)

def summarize_alignment_statistics(alignment):
    """Summarize count correlations and source-by-ZIP association.

    Input Parameters:
    alignment : pandas.DataFrame
        Selected ZIP rows with Community and Officer counts.

    Returns:
    pandas.DataFrame: Pearson, Spearman, chi-square and Cramer's V statistics.

    Outputs saved to disk: None
    """
    counts = alignment[["Community", "Officer"]]
    rows = []
    if len(counts) >= 2 and counts.nunique().gt(1).all():
        for name, function in [("Pearson", stats.pearsonr), ("Spearman", stats.spearmanr)]:
            r, p = function(counts["Community"], counts["Officer"])
            rows.append(dict(statistic=name, value=r, p_value=p))
    if len(counts) >= 2 and counts.sum().gt(0).all() and counts.sum(axis=1).gt(0).all():
        chi2, p, dof, expected = stats.chi2_contingency(counts)
        rows.append(dict(statistic="Chi-square", value=chi2, p_value=p, minimum_expected=expected.min()))
        rows.append(dict(statistic="Cramer's V", value=np.sqrt(chi2 / counts.to_numpy().sum())))
    return pd.DataFrame(rows, columns=["statistic", "value", "p_value", "minimum_expected"])

def compare_crime_and_activity(calls, crime, start, end):
    """Compare ZIP-level counts in the same half-open local date interval.

    Input Parameters:
    calls : pandas.DataFrame
        Cleaned dispatch incidents with Date, ZIP_Code and Initiator.
    crime : pandas.DataFrame
        Prepared crime rows with Date, ZIP_Code and Case_Number.
    start, end : str
        Inclusive start and exclusive end dates.

    Returns:
    tuple: ZIP-level counts and pairwise Spearman correlation matrix.

    Outputs saved to disk: None
    """
    calls = calls.loc[calls["Date"].ge(start) & calls["Date"].lt(end)]
    crime = crime.loc[crime["Date"].ge(start) & crime["Date"].lt(end)]
    counts = pd.crosstab(calls["ZIP_Code"], calls["Initiator"]).reindex(columns=["Community", "Officer"], fill_value=0)
    # No matched crime record remains missing, rather than assuming zero crime.
    comparison = counts.join(crime.groupby("ZIP_Code")["Case_Number"].nunique().rename("Crime_Cases"))
    return comparison, comparison.corr(method="spearman")
