"""Summarize weekly Spearman correlations for recorded Berkeley 911 call types."""

import pandas as pd


def summarize_correlations(weekly_counts, minimum_weeks):
    """Calculate correlations between weekly call-type counts and call-related stops.

    Input Parameters:
    weekly_counts : pandas.DataFrame
        Weekly counts by call type with the aligned call-related stop count
        and the coverage flags for both sources.
    minimum_weeks : int
        Minimum number of weeks with a positive call count for a type to
        appear in the figure.

    Returns:
    pandas.DataFrame: One row per call type with its correlation, coverage,
        and any reason the estimate is unavailable or flagged as sparse.

    Outputs saved to disk: None
    """
    results = []
    for call_type, rows in weekly_counts.groupby("call_type"):
        compared = rows.loc[rows["calls_covered"] & rows["stops_covered"]]
        calls = compared["calls_911"]
        stops = compared["call_related_stops"]
        weeks_with_calls = int(calls.gt(0).sum())
        sparse = weeks_with_calls < minimum_weeks
        correlation = float("nan")

        if len(compared) < 2:
            status = "Undefined: fewer than two shared weeks"
        elif calls.nunique() == 1 or stops.nunique() == 1:
            status = "Undefined: constant weekly counts"
        else:
            # average tied ranks before correlating the two series across the same weeks
            correlation = calls.rank(method="average").corr(stops.rank(method="average"))
            status = f"Sparse: fewer than {minimum_weeks} weeks with calls" if sparse else "Available"

        results.append({
            "call_type": call_type,
            "total_calls": calls.sum(),
            "weeks_with_calls": weeks_with_calls,
            "weeks_compared": len(compared),
            "spearman_rho": correlation,
            "sparse": sparse,
            "status": status,
        })
    return pd.DataFrame(results).sort_values(
        ["spearman_rho", "call_type"], ascending=[False, True], ignore_index=True
    )