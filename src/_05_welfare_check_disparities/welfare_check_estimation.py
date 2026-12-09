"""Estimate recorded welfare check outcomes and duration summaries."""
import pandas as pd
from scipy import stats
from .welfare_check_cleaning import OUTCOMES

def summarize_outcome_rates(welfare, group_col):
    """Calculate outcome counts and rates for each recorded group.

    Input Parameters:
    welfare : pandas.DataFrame
        Cleaned person-stop records with Boolean outcome columns.
    group_col : str
        Demographic grouping column.

    Returns:
    pandas.DataFrame: Counts, known-outcome denominators, rates and sparse flags.

    Outputs saved to disk: None
    """
    rows = welfare.melt(id_vars=[group_col], value_vars=list(OUTCOMES), var_name="outcome", value_name="recorded")
    rates = rows.groupby([group_col, "outcome"])["recorded"].agg(count="sum", eligible="count").reset_index()
    rates["rate_pct"] = 100 * rates["count"] / rates["eligible"].where(rates["eligible"].gt(0))
    rates["sparse_cell"] = rates["eligible"].between(1, 29)
    return rates

def summarize_duration(welfare, group_col):
    """Summarize nonmissing durations for each recorded group.

    Input Parameters:
    welfare : pandas.DataFrame
        Cleaned welfare records with StopDuration in minutes.
    group_col : str
        Demographic grouping column.

    Returns:
    pandas.DataFrame: Counts, means, medians and standard deviations.

    Outputs saved to disk: None
    """
    return welfare.groupby(group_col)["StopDuration"].agg(["count", "mean", "median", "std"]).reset_index()

def test_group_differences(welfare, minimum_records=10):
    """Compare housing and arrest, and ethnicity and duration.

    Input Parameters:
    welfare : pandas.DataFrame
        Cleaned welfare records with housing, ethnicity, arrest and duration.
    minimum_records : int
        Minimum valid durations per ethnicity for Kruskal–Wallis.

    Returns:
    tuple: Test summary DataFrame and chi-square expected-count DataFrame.

    Outputs saved to disk: None
    """
    contingency = pd.crosstab(welfare["PerceivedPersonUnhoused"], welfare["Arrest"])
    results = []
    expected_table = pd.DataFrame()
    if min(contingency.shape) >= 2:
        chi2, p, dof, expected = stats.chi2_contingency(contingency)
        expected_table = pd.DataFrame(expected, index=contingency.index, columns=contingency.columns)
        results.append(dict(test="Housing and arrest: chi-square", statistic=chi2, p_value=p, status="Sparse expected counts" if (expected < 5).any() else "Available"))
    else:
        results.append(dict(test="Housing and arrest: chi-square", status="Undefined: insufficient categories"))
    groups = [g["StopDuration"].dropna() for _, g in welfare.groupby("PerceivedEthnicity")]
    groups = [g for g in groups if len(g) >= minimum_records]
    if len(groups) >= 2 and pd.concat(groups).nunique() > 1:
        statistic, p = stats.kruskal(*groups)
        results.append(dict(test="Ethnicity and duration: Kruskal–Wallis", statistic=statistic, p_value=p, status="Available"))
    else:
        results.append(dict(test="Ethnicity and duration: Kruskal–Wallis", status="Undefined: insufficient variation or groups"))
    return pd.DataFrame(results), expected_table
