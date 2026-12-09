"""Plot geographic alignment and crime correlations."""
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns

def plot_alignment(alignment, save_path=None):
    """Plot ratios and geographic shares for selected ZIP codes.

    Input Parameters:
    alignment : pandas.DataFrame
        Selected geographic alignment rows.
    save_path : str, pathlib.Path, or None
        Optional figure output path.

    Returns:
    matplotlib.figure.Figure: Ratio and proportionality panels.

    Outputs saved to disk: Figure if save_path is supplied.
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    alignment["Alignment_Ratio"].sort_values().plot.barh(ax=axes[0], color="blue")
    axes[0].axvline(1, color="black", linestyle="--")
    axes[0].set(xlabel="Officer share / community share", ylabel="ZIP code", title="Geographic alignment ratio")
    x, y = alignment["Community_Share"], alignment["Officer_Share"]
    axes[1].scatter(x, y, color="blue")
    limit = max(x.max(), y.max())
    axes[1].plot([0, limit], [0, limit], "k--")
    for zipcode in alignment.index:
        axes[1].annotate(str(zipcode), (x.loc[zipcode], y.loc[zipcode]), fontsize=8)
    axes[1].set(xlabel="Community share", ylabel="Officer share", title="Geographic proportionality")
    if save_path is not None:
        path = Path(save_path); path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig

def plot_crime_correlations(correlations, save_path=None):
    """Plot the Spearman correlation matrix.

    Input Parameters:
    correlations : pandas.DataFrame
        Correlation matrix from compare_crime_and_activity.
    save_path : str, pathlib.Path, or None
        Optional figure output path.

    Returns:
    matplotlib.figure.Figure: Annotated correlation heatmap.

    Outputs saved to disk: Figure if save_path is supplied.
    """
    fig, ax = plt.subplots(figsize=(7, 5), layout="constrained")
    sns.heatmap(correlations, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax)
    ax.set_title("Geographic associations: crime and police activity")
    if save_path is not None:
        path = Path(save_path); path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180, facecolor="white")
    return fig
