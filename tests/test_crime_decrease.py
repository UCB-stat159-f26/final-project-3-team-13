"""Tests for notebook 02's crime analysis."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._02_crime_decrease import (
    crime_cleaning as cleaning,
    crime_estimation as estimation,
    crime_plotting as plotting,
)


def crime_record(case_id, date="2026-01-15T12:00:00Z", **overrides):
    record = {"Case_Number": case_id, "Occurred_Datetime": date, "City": "Berkeley",
              "Incident_Type": "Theft", "ZIP_Code": "94704"}
    record.update(overrides)
    return record


def monthly_cases():
    months = pd.period_range("2016-01", "2026-07", freq="M")
    return pd.DataFrame({"month": [*months, months[-2]],
                         "year": [*months.year, 2026]})


class CrimeDecreaseTests(unittest.TestCase):
    # count each eligible case once and assign its month using berkeley time
    def test_cleaning_audit_and_local_month(self):
        record = crime_record(" 001 ", "2026-07-01T06:30:00Z", City=" BERKELEY ")
        raw = pd.DataFrame([record, record.copy(), crime_record(" "),
                            crime_record("invalid", "bad date"),
                            crime_record("outside", City="Oakland")])
        cases, audit = cleaning.clean_crime_data(raw)
        self.assertEqual(cases["Case_Number"].tolist(), ["001"])
        self.assertEqual(cases["month"].tolist(), [pd.Period("2026-06")])
        self.assertEqual(cases["year"].tolist(), [2026])
        self.assertEqual(audit.set_index("Stage")["Count"].to_dict(), {
            "Source records": 5, "Records located in Berkeley": 4,
            "Records with a case number": 3, "Records with a usable date": 2,
            "Distinct eligible cases": 1,
        })

    # flag a repeated case number when its dates or incident types disagree
    def test_conflicting_case_records(self):
        for field, value, message in [
            ("Occurred_Datetime", "2026-01-16T12:00:00Z",
             "1 cases have conflicting dates and 0 have conflicting incident types"),
            ("Incident_Type", "Burglary",
             "0 cases have conflicting dates and 1 have conflicting incident types"),
        ]:
            with self.subTest(field=field):
                record = crime_record("001")
                raw = pd.DataFrame([record, {**record, field: value}])
                with self.assertRaisesRegex(ValueError, message):
                    cleaning.clean_crime_data(raw)

    # check every month in the series and compare january through june across both years
    def test_monthly_coverage_and_half_year_comparison(self):
        monthly, comparison = estimation.summarize_monthly_crime(monthly_cases())
        self.assertTrue(monthly.index.equals(pd.period_range("2016-01", "2026-06", freq="M")))
        self.assertEqual(monthly.tolist(), [1] * 125 + [2])
        self.assertEqual(comparison.index.tolist(), list(range(1, 7)))
        self.assertEqual(comparison.columns.tolist(), [2025, 2026])
        self.assertEqual(comparison[2025].tolist(), [1] * 6)
        self.assertEqual(comparison[2026].tolist(), [1] * 5 + [2])

    # check that the error names the missing month
    def test_missing_interior_month_is_reported(self):
        cases = monthly_cases()
        cases = cases.loc[cases["month"] != pd.Period("2020-03")]
        with self.assertRaisesRegex(ValueError, "Months without records:.*2020-03"):
            estimation.summarize_monthly_crime(cases)

    # reconcile incident changes with the citywide total and keep the five largest shifts in each direction
    def test_incident_changes_and_highlight_limits(self):
        cases = monthly_cases()
        cases["Incident_Type"] = "Stable"
        cases.loc[cases.index[-1], "Incident_Type"] = None
        rows = []
        for count in range(1, 7):
            for year, direction in [(2025, "Down"), (2026, "Up")]:
                rows.extend([(pd.Period(f"{year}-01"), year, f"{direction} {count}")] * count)
        rows.append((pd.Period("2026-07"), 2026, "Outside window"))
        cases = pd.concat([cases, pd.DataFrame(rows, columns=cases.columns)], ignore_index=True)
        types, highlights = estimation.summarize_incident_changes(cases)
        self.assertNotIn("Outside window", types.index)
        self.assertEqual(types.loc["Unknown", [2025, 2026, "change"]].tolist(), [0, 1, 1])
        self.assertEqual(types.loc["Stable", [2025, 2026, "change"]].tolist(), [6, 6, 0])
        for count in range(1, 7):
            self.assertEqual(types.loc[f"Up {count}", "change"], count)
            self.assertEqual(types.loc[f"Down {count}", "change"], -count)
        _, comparison = estimation.summarize_monthly_crime(cases)
        self.assertEqual(types["change"].sum(), comparison[2026].sum() - comparison[2025].sum())
        self.assertEqual(highlights.index.tolist(),
                         [f"Down {i}" for i in range(6, 1, -1)] +
                         [f"Up {i}" for i in range(2, 7)])

    # check zip ordering and account for cases with unusable zip codes in each year
    def test_zip_validity_order_and_yearly_totals(self):
        raw = pd.DataFrame([
            crime_record("1", "2024-06-01T12:00:00Z", ZIP_Code="01234"),
            crime_record("2", "2025-01-15T12:00:00Z", ZIP_Code="00000"),
            crime_record("3", ZIP_Code=" 94704 "), crime_record("4", ZIP_Code="94704"),
            crime_record("5", ZIP_Code="bad"), crime_record("6", ZIP_Code=None),
            crime_record("7", Incident_Type="Burglary"),
            crime_record("8", "2026-07-01T12:00:00Z"),
        ])
        cases, _ = cleaning.clean_crime_data(raw)
        counts, missing = estimation.summarize_zip_counts(cases, "Theft")
        self.assertEqual(counts.index.tolist(), ["94704", "01234"])
        self.assertEqual(counts.columns.tolist(), [2024, 2025, 2026])
        self.assertEqual(counts.loc["94704"].tolist(), [0, 0, 2])
        self.assertEqual(counts.loc["01234"].tolist(), [1, 0, 0])
        self.assertEqual(missing.to_dict(), {2024: 0, 2025: 1, 2026: 2})
        self.assertEqual((counts.sum() + missing).to_dict(), {2024: 1, 2025: 1, 2026: 4})

    # check when the rolling average starts and when the first month drops out
    def test_trend_figure_uses_trailing_twelve_months(self):
        cases = monthly_cases()
        cases = pd.concat([cases, cases.iloc[[0]]], ignore_index=True)
        monthly, comparison = estimation.summarize_monthly_crime(cases)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "trend.png"
            fig = plotting.plot_crime_trends(monthly, comparison, save_path=path)
            self.addCleanup(plt.close, fig)
            self.assertGreater(path.stat().st_size, 0)
            average = next(line for line in fig.axes[0].lines
                           if line.get_label() == "Trailing 12-month average")
            values = average.get_ydata()
            self.assertTrue(pd.isna(values[:11]).all())
            self.assertAlmostEqual(values[11], 13 / 12)
            self.assertAlmostEqual(values[12], 1)

    # check the message shown when the selected incident type has no usable zip codes
    def test_incident_figure_without_usable_zips(self):
        cases, _ = cleaning.clean_crime_data(pd.DataFrame([crime_record("1", ZIP_Code=None)]))
        _, highlights = estimation.summarize_incident_changes(cases)
        counts, _ = estimation.summarize_zip_counts(cases, "Theft")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "incident_changes.png"
            fig = plotting.plot_incident_changes(highlights, counts, "Theft", save_path=path)
            self.addCleanup(plt.close, fig)
            self.assertGreater(path.stat().st_size, 0)
            self.assertIn("No usable ZIP records", [label.get_text() for label in fig.axes[1].texts])
