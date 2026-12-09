"""Plot welfare check outcome rates and recorded durations."""
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from .welfare_check_cleaning import OUTCOMES

def plot_outcome_rates(rates, group_col, save_path=None):
    """Plot group outcome percentages using a common scale.

    Input Parameters:
    rates : pandas.DataFrame
        Tidy output from summarize_outcome_rates.
    group_col : str
        Demographic grouping column.
    save_path : str, pathlib.Path, or None
        Optional output path.

    Returns:
    matplotlib.figure.Figure: Annotated outcome heatmap.

    Outputs saved to disk: Figure if save_path is supplied.
    """
    matrix = rates.pivot(index=group_col, columns="outcome", values="rate_pct").reindex(columns=list(OUTCOMES)).astype(float)
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    sns.heatmap(matrix, annot=True, fmt=".1f", cmap="Blues", vmin=0, vmax=100, ax=ax, cbar_kws={"label": "Recorded outcome (%)"})
    ax.set(title="Recorded welfare check outcomes", xlabel="Outcome", ylabel=group_col)
    if save_path is not None:
        path = Path(save_path); path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig

def plot_duration_distributions(welfare, group_col, save_path=None):
    """Plot recorded durations by demographic group.

    Input Parameters:
    welfare : pandas.DataFrame
        Cleaned welfare records with StopDuration.
    group_col : str
        Demographic grouping column.
    save_path : str, pathlib.Path, or None
        Optional output path.

    Returns:
    matplotlib.figure.Figure: Horizontal duration boxplots.

    Outputs saved to disk: Figure if save_path is supplied.
    """
    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    sns.boxplot(data=welfare, y=welfare[group_col].astype(str), x="StopDuration", ax=ax, color="lightblue")
    ax.set(title="Recorded welfare check duration", xlabel="Duration (minutes)", ylabel=group_col)
    if save_path is not None:
        path = Path(save_path); path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig
