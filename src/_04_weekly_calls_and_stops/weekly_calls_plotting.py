"""Plot weekly call-type correlations from a prepared summary table."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from .weekly_calls_cleaning import UNKNOWN_CALL_TYPE


def plot_call_type_correlations(correlations, save_path=None):
    """Plot each displayed call type and the number of weeks in which it occurred.

    Input Parameters:
    correlations : pandas.DataFrame
        Prepared correlation table with call_type, spearman_rho,
        weeks_with_calls, weeks_compared, and sparse. The saved CSV has
        the same columns.
    save_path : str, pathlib.Path, or None, optional
        File path for saving the figure.

    Returns:
    matplotlib.figure.Figure: Horizontal dot plot sorted by signed correlation.

    Outputs saved to disk: Saves the figure at save_path when provided
    """
    shown = correlations.loc[
        ~correlations["sparse"] & correlations["spearman_rho"].notna()
        & correlations["call_type"].ne(UNKNOWN_CALL_TYPE)
    ].sort_values(["spearman_rho", "call_type"], ascending=[False, True])
    if shown.empty:
        raise ValueError("No recorded call types meet the display cutoff with a defined correlation.")

    positions = range(len(shown))
    fig, ax = plt.subplots(figsize=(9.3, 1.5 + 0.24 * len(shown)), layout="constrained")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="grey", linewidth=0.7)
    ax.grid(axis="x", color="grey", linewidth=0.7)
    ax.axvline(0, color="black", linewidth=1.15)
    ax.scatter(shown["spearman_rho"], positions, color="blue", s=33, zorder=3)

    limit = max(0.20, shown["spearman_rho"].abs().max() + 0.05)
    ax.set(
        yticks=positions,
        yticklabels=shown["call_type"],
        ylim=(len(shown) - 0.5, -0.5),
        xlim=(-limit, limit),
        xlabel="Spearman correlation with weekly call-related stops",
    )
    ax.xaxis.set_major_locator(MaxNLocator(nbins=6, symmetric=True))
    ax.tick_params(axis="y", length=0, pad=8, labelsize=10)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("black")
    ax.set_title(f"Berkeley 911 call types and call-related stops | {shown['weeks_compared'].iloc[0]} weeks",
                 loc="left", pad=18, fontsize=13, fontweight="bold")

    ax.text(1.03, 1.001, "Weeks with calls", transform=ax.transAxes, fontsize=9, va="bottom")
    for pos, count in zip(positions, shown["weeks_with_calls"]):
        ax.text(1.03, pos, str(count), transform=ax.get_yaxis_transform(),
                va="center", fontsize=9, color="black")

    if save_path is not None:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig