from pathlib import Path

import matplotlib.pyplot as plt


def save_figure(fig, save_path):
    """Save a figure at 150 dpi, creating parent directories as needed.

    parameters:
    fig : matplotlib.figure.Figure
        Figure to write with a tight bounding box.
    save_path : str or pathlib.Path or None
        Output filename. Passing None skips the file write.

    Returns:
    None
        The figure stays open for the caller.
    """

    if save_path is not None:

        path = Path(save_path)

        # Create the output directory if necessary.
        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Save the figure at a suitable resolution.
        fig.savefig(
            path,
            dpi=150,
            bbox_inches="tight"
        )

def plot_crime_trends(
    monthly,
    comparison,
    save_path=None
):
    """Plot monthly crime trends and the January through June comparison.

    parameters:
    monthly : pandas.Series
        Monthly case counts in chronological order with a monthly PeriodIndex
        covering January 2016 through June 2026.
    comparison : pandas.DataFrame
        Counts for January through June in month order with integer columns
        2025 and 2026, as returned by summarize_monthly_crime.
    save_path : str or pathlib.Path, optional
        Output filename for saving a copy of the figure.

    Returns:
    matplotlib.figure.Figure
        Two panels showing monthly counts with a trailing 12-month mean and
        grouped monthly bars with the overall percentage change.
    """

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(11, 7),
        layout="constrained"
    )

    # Convert monthly periods to timestamps for plotting.
    dates = monthly.index.to_timestamp()

    # Calculate a trailing 12-month average to smooth
    # seasonal fluctuations in recorded case counts.
    rolling_average = monthly.rolling(12).mean()

    # Panel 1: Long-term monthly crime trends.
    axes[0].plot(
        dates,
        monthly,
        color="#709bb0",
        label="Monthly count"
    )

    axes[0].plot(
        dates,
        rolling_average,
        color="#163e56",
        linewidth=2.5,
        label="Trailing 12-month average"
    )

    axes[0].set(
        title=(
            "Recorded cases in Berkeley, "
            "January 2016 to June 2026"
        ),
        ylabel="Distinct cases"
    )

    axes[0].legend(frameon=False)

    # Panel 2: Compare the same six months in each year.
    comparison.plot.bar(
        ax=axes[1],
        color=["#709bb0", "#ab532b"],
        rot=0
    )

    # Calculate the overall percentage change.
    totals = comparison.sum()

    change = totals[2026] - totals[2025]

    pct_change = (
        change / totals[2025] * 100
        if totals[2025] != 0
        else float("nan")
    )

    axes[1].set(
        title=f"January–June comparison ({pct_change:+.1f}%)",
        xlabel="",
        ylabel="Distinct cases"
    )

    axes[1].set_xticklabels([
        "Jan", "Feb", "Mar",
        "Apr", "May", "Jun"
    ])

    axes[1].legend(
        title=None,
        frameon=False
    )

    # Remove unnecessary plot borders.
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)

    save_figure(fig, save_path)

    return fig

def plot_incident_changes(
    highlights,
    zip_counts,
    focus,
    save_path=None
):
    """Plot changes by incident type and ZIP counts for the selected type.

    parameters:
    highlights : pandas.DataFrame
        Incident types indexed by name with columns 2025, 2026, and change
        from summarize_incident_changes.
    zip_counts : pandas.DataFrame
        ZIP-indexed counts for focus, with columns 2024, 2025, and 2026 in
        that order, sorted by descending 2026 count.
    focus : str
        Incident type represented by zip_counts.
    save_path : str or pathlib.Path, optional
        Output filename for saving a copy of the figure.

    Returns:
    matplotlib.figure.Figure
        Two panels showing signed changes and counts by ZIP. An empty ZIP
        table produces a message in the second panel.
    """

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(12, 9),
        layout="constrained"
    )

    # Panel 1: Largest increases and decreases
    # in recorded cases by incident type.
    labels = [
        f"{name} ({row[2025]:,} to {row[2026]:,})"
        for name, row in highlights.iterrows()
    ]

    # Use blue for decreases and orange for increases.
    colors = [
        "#36758a" if value < 0 else "#ab532b"
        for value in highlights["change"]
    ]

    axes[0].barh(
        labels,
        highlights["change"],
        color=colors
    )

    # Add a reference line separating increases
    # from decreases.
    axes[0].axvline(
        0,
        color="#444444",
        linewidth=0.8
    )

    # Use a symmetric horizontal axis around zero.
    extent = (
        max(1, highlights["change"].abs().max()) * 1.08
        if not highlights.empty
        else 1
    )

    axes[0].set(
        xlim=(-extent, extent),
        title=(
            "Largest changes by incident type, "
            "January–June"
        ),
        xlabel="Change in distinct cases (2026 minus 2025)"
    )

    # Panel 2: Compare the selected incident type
    # across ZIP codes and years.
    if not zip_counts.empty:

        zip_counts.plot.bar(
            ax=axes[1],
            rot=40,
            color=[
                "#a7bfc6",
                "#36758a",
                "#ab532b"
            ]
        )

        axes[1].legend(
            title=None,
            frameon=False
        )

        # Highlight the ZIP code with the highest
        # number of recorded cases in 2026.
        priority_zip = zip_counts.index[0]

        # Select the first bar from the 2026 series.
        bar = axes[1].containers[2][0]

        axes[1].annotate(
            f"{zip_counts.loc[priority_zip, 2026]:,} cases",
            (
                bar.get_x() + bar.get_width() / 2,
                bar.get_height()
            ),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            weight="bold"
        )

        # Leave room above the bars for annotations.
        axes[1].margins(y=0.15)

    else:

        # Handle cases where no usable ZIP codes exist.
        axes[1].text(
            0.5,
            0.5,
            "No usable ZIP records",
            transform=axes[1].transAxes,
            ha="center"
        )

    axes[1].set(
        title=f"{focus} by recorded ZIP, January–June",
        xlabel="Recorded ZIP code",
        ylabel="Distinct cases"
    )

    # Remove unnecessary plot borders.
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)

    save_figure(fig, save_path)

    return fig