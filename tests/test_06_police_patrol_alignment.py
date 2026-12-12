"""Tests for the police patrol alignment analysis."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._06_police_patrol_alignment import (
    patrol_alignment_cleaning as cleaning,
    patrol_alignment_estimation as estimation,
    patrol_alignment_plotting as plotting,
)


def call_record(incident_id, **overrides):
    """Build a source incident with defaults for a Berkeley community call."""
    record = {
        "Incident_Number": incident_id, "Source": "Telephone",
        "ZIP_Code": "94704", "CreateDatetime": "2024/01/01 07:59:00+00",
        "City": "BERKELEY",
    }
    record.update(overrides)
    return record


def crime_record(case_id, **overrides):
    """Build a crime row for a case recorded within the comparison interval."""
    record = {"Case_Number": case_id, "ZIP_Code": "94704",
              "Occurred_Datetime": "2024/01/02 08:00:00+00"}
    record.update(overrides)
    return record


class PatrolAlignmentTests(unittest.TestCase):
    # check classification, local time, duplicates, and the audit counts
    def test_clean_calls_and_audit(self):
        telephone = call_record("telephone")
        raw = pd.DataFrame([
            telephone, telephone.copy(), call_record("911", Source="911 Call"),
            call_record("online", Source="OnLine"),
            call_record("officer", Source="Officer Initiated", ZIP_Code="94703"),
            call_record("other", Source="Other"), call_record("outside", City="OAKLAND"),
            call_record("unknown_zip", ZIP_Code="", CreateDatetime=""),
        ])
        calls, audit = cleaning.clean_calls(raw)
        rows = calls.set_index("Incident_Number")
        self.assertEqual(rows.Initiator.to_dict(), {
            "telephone": "Community", "911": "Community", "online": "Community",
            "officer": "Officer", "unknown_zip": "Community",
        })
        self.assertEqual(rows.loc["telephone", "Date"], pd.Timestamp("2023-12-31 23:59"))
        self.assertEqual(rows.loc["officer", "ZIP_Code"], 94703)
        self.assertTrue(pd.isna(rows.loc["unknown_zip", "ZIP_Code"]))
        self.assertTrue(pd.isna(rows.loc["unknown_zip", "Date"]))
        self.assertEqual(audit.Count.tolist(), [8, 7, 5, 1, 1])
        self.assertNotIn("Initiator", raw.columns)

    # reject ambiguous IDs before selecting the geographic sample
    def test_invalid_and_conflicting_incident_ids(self):
        for key in ("", " ", None):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "Missing incident IDs"):
                    cleaning.clean_calls(pd.DataFrame([call_record(key)]))
        for field, value in [("Source", "Officer Initiated"), ("City", "OAKLAND"), ("ZIP_Code", "94703")]:
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, "Conflicting incident IDs"):
                    cleaning.clean_calls(pd.DataFrame([call_record("same"), call_record("same", **{field: value})]))

    # verify shares, zero denominators, and excluded missing geography
    def test_alignment_ratios_and_denominators(self):
        calls = pd.DataFrame({"ZIP_Code": [1, 1, 1, 2, 3, None, 1],
                              "Initiator": ["Community", "Community", "Officer", "Officer", "Community", "Officer", "Other"]})
        alignment = estimation.calculate_alignment_ratio(calls)
        self.assertEqual(alignment.Total.sum(), 5)
        self.assertAlmostEqual(alignment.Community_Share.sum(), 1)
        self.assertAlmostEqual(alignment.Officer_Share.sum(), 1)
        self.assertAlmostEqual(alignment.loc[1, "Alignment_Ratio"], 0.75)
        self.assertTrue(pd.isna(alignment.loc[2, "Alignment_Ratio"]))
        self.assertEqual(alignment.loc[3, "Alignment_Ratio"], 0)
        with self.assertRaisesRegex(ValueError, "Both initiation groups"):
            estimation.calculate_alignment_ratio(calls.loc[calls.Initiator.eq("Officer")])

    # perfectly proportional counts give correlation one and no chi-square association
    def test_alignment_statistics(self):
        alignment = pd.DataFrame({"Community": [10, 20, 30], "Officer": [5, 10, 15]})
        results = estimation.summarize_alignment_statistics(alignment).set_index("statistic")
        for metric in ("Pearson", "Spearman"):
            self.assertAlmostEqual(results.loc[metric, "value"], 1)
        for metric in ("Chi-square", "Cramer's V"):
            self.assertAlmostEqual(results.loc[metric, "value"], 0)
        self.assertGreater(results.loc["Chi-square", "minimum_expected"], 0)
        self.assertTrue(estimation.summarize_alignment_statistics(alignment.iloc[:1]).empty)

    # count distinct crime cases within the same local half-open date interval
    def test_crime_cleaning_and_comparison(self):
        raw = pd.DataFrame([
            crime_record("a"), crime_record("a"), crime_record("b"),
            crime_record("before", Occurred_Datetime="2024/01/01 07:59:00+00"),
            crime_record("end", Occurred_Datetime="2026/01/01 08:00:00+00"),
            crime_record("", ZIP_Code="", Occurred_Datetime=""),
        ])
        crime = cleaning.clean_crime(raw)
        self.assertEqual(crime.iloc[3].Date, pd.Timestamp("2023-12-31 23:59"))
        self.assertTrue(pd.isna(crime.iloc[-1].Case_Number))
        self.assertTrue(pd.isna(crime.iloc[-1].ZIP_Code))
        calls = pd.DataFrame({"ZIP_Code": [94704, 94704, 94703, 94703, 94704],
                              "Initiator": ["Community", "Officer", "Community", "Officer", "Officer"],
                              "Date": pd.to_datetime(["2024-01-01"] * 4 + ["2026-01-01"])})
        comparison, correlations = estimation.compare_crime_and_activity(calls, crime, "2024-01-01", "2026-01-01")
        self.assertEqual(comparison.loc[94704, "Crime_Cases"], 2)
        self.assertEqual(comparison.loc[94704, "Officer"], 1)
        self.assertTrue(pd.isna(comparison.loc[94703, "Crime_Cases"]))
        self.assertEqual(correlations.shape, (3, 3))

    # inspect proportionality panels and ensure both plot exports are readable
    def test_figures_export_and_reference_lines(self):
        alignment = estimation.calculate_alignment_ratio(pd.DataFrame({
            "ZIP_Code": [94703, 94703, 94704, 94704, 94704],
            "Initiator": ["Community", "Officer", "Community", "Community", "Officer"],
        }))
        correlations = pd.DataFrame({"Community": [1.0, 0.5], "Officer": [0.5, 1.0]}, index=["Community", "Officer"])
        with TemporaryDirectory() as directory:
            alignment_path = Path(directory) / "figures" / "alignment.png"
            crime_path = Path(directory) / "figures" / "crime.png"
            figure = plotting.plot_alignment(alignment, save_path=alignment_path)
            self.addCleanup(plt.close, figure)
            heatmap = plotting.plot_crime_correlations(correlations, save_path=crime_path)
            self.addCleanup(plt.close, heatmap)
            self.assertEqual(len(figure.axes), 2)
            self.assertEqual(list(figure.axes[0].lines[0].get_xdata()), [1, 1])
            self.assertEqual(set(t.get_text() for t in figure.axes[1].texts), {"94703", "94704"})
            self.assertEqual([t.get_text() for t in heatmap.axes[0].get_xticklabels()], ["Community", "Officer"])
            for path in (alignment_path, crime_path):
                self.assertGreater(plt.imread(path).size, 0)


if __name__ == "__main__":
    unittest.main()
