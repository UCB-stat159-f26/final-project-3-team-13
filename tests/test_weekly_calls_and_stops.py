"""Tests for the weekly calls and stops analysis"""

from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._04_weekly_calls_and_stops import (
    weekly_calls_cleaning as cleaning,
    weekly_calls_estimation as estimation,
    weekly_calls_plotting as plotting,
)


def call_record(incident_id, **overrides):
    """Build a dispatch record with defaults for source, city, and type."""
    record = {
        "Incident_Number": incident_id,
        "CreateDatetime": "2024/01/08 07:59:00+00",
        "Call_Type": "CFS 415 - Disturbance",
        "Source": "911 Call",
        "City": "BERKELEY",
    }
    record.update(overrides)
    return record


def stop_record(stop_id, **overrides):
    """Build a person row with defaults for a call-related Berkeley stop."""
    record = {
        "LEA_Record_ID": stop_id,
        "PersonNum": 1,
        "StopDate": "01/08/2024",
        "City": "BERKELEY",
        "CallForService": "Y",
        "TypeOfStopDesc": "Vehicular Stop",
    }
    record.update(overrides)
    return record


class WeeklyCallsAndStopsTests(unittest.TestCase):
    # check that calls use berkeley dates and conflicting ids raise an error
    def test_calls_use_pacific_dates_and_check_ids_before_filtering(self):
        sunday = call_record("sunday", Call_Type=" ")
        monday = call_record("monday", CreateDatetime="2024/01/08 08:00:00+00")
        records = [
            sunday,
            sunday.copy(),
            monday,
            call_record("undated", CreateDatetime=""),
            call_record("outside", City="OAKLAND"),
        ]
        cleaned = cleaning.clean_calls(pd.DataFrame(records)).set_index("Incident_Number")

        self.assertEqual(cleaned.index.tolist(), ["sunday", "monday", "undated"])
        self.assertEqual(cleaned.loc["sunday", "date"], pd.Timestamp("2024-01-07"))
        self.assertEqual(cleaned.loc["monday", "date"], pd.Timestamp("2024-01-08"))
        self.assertEqual(cleaned.loc["sunday", "Call_Type"], cleaning.UNKNOWN_CALL_TYPE)
        self.assertTrue(pd.isna(cleaned.loc["undated", "date"]))

        records.append(call_record("sunday", Call_Type=" ", Source="Telephone"))
        with self.assertRaisesRegex(ValueError, "conflicting"):
            cleaning.clean_calls(pd.DataFrame(records))

    # check that a stop with several people counts once and conflicting records raise an error
    def test_stops_count_multiple_people_once_and_reject_conflicts(self):
        records = [
            stop_record("shared"),
            stop_record("shared", PersonNum=2),
            stop_record("other_type", TypeOfStopDesc="Pedestrian Stop"),
            stop_record("outside", City="OAKLAND"),
        ]
        cleaned = cleaning.clean_stops(pd.DataFrame(records))
        self.assertEqual(cleaned["LEA_Record_ID"].tolist(), ["shared", "other_type"])

        for field, value in [("CallForService", "N"), ("City", "OAKLAND"), ("StopDate", "01/09/2024")]:
            with self.subTest(field=field):
                conflict = stop_record("shared", PersonNum=3, **{field: value})
                with self.assertRaisesRegex(ValueError, "conflicting"):
                    cleaning.clean_stops(pd.DataFrame(records + [conflict]))

    # check that weeks with missing records stay separate from weeks with zero events
    def test_weekly_counts_keep_coverage_gaps_distinct_from_zeros(self):
        days = pd.date_range("2024-01-02", "2024-01-30")
        calls = pd.DataFrame({
            "date": days,
            "Source": "Telephone",
            "Call_Type": "Non-911 type",
        })
        for day, label in [("2024-01-08", "Type A"), ("2024-01-22", "Type B")]:
            calls.loc[calls["date"].eq(day), ["Source", "Call_Type"]] = ["911 Call", label]

        stops = pd.DataFrame({"date": days[days != "2024-01-17"], "CallForService": "N"})
        stops.loc[stops["date"].isin(pd.to_datetime(["2024-01-08", "2024-01-10"])), "CallForService"] = "Y"

        weekly = cleaning.build_weekly_counts(calls, stops)
        week_starts = weekly["week_start"].drop_duplicates().dt.strftime("%m-%d").tolist()
        self.assertEqual(week_starts, ["01-08", "01-15", "01-22"])
        self.assertEqual(weekly["call_type"].unique().tolist(), ["Type A", "Type B"])
        first = weekly.loc[weekly["week_start"].eq("2024-01-08")]
        self.assertEqual(first["calls_911"].tolist(), [1, 0])
        self.assertEqual(first["call_related_stops"].tolist(), [2, 2])
        gap = weekly.loc[weekly["week_start"].eq("2024-01-15")]
        self.assertTrue(gap["calls_covered"].all())
        self.assertFalse(gap["stops_covered"].any())
        self.assertTrue(gap["call_related_stops"].isna().all())
        last = weekly.loc[weekly["week_start"].eq("2024-01-22")]
        self.assertEqual(last["calls_911"].tolist(), [0, 1])
        self.assertEqual(last["call_related_stops"].tolist(), [0, 0])

    # check tied ranks and how the summary handles rare types and counts that never change
    def test_spearman_uses_tied_ranks_and_keeps_sparse_and_constant_types(self):
        weekly = pd.DataFrame([
            {"call_type": call_type, "calls_911": calls, "call_related_stops": stops,
             "calls_covered": True, "stops_covered": covered}
            for call_type, counts in [
                ("Tied", [1, 1, 2, 3, 100]),
                ("Sparse", [0, 0, 0, 2, 100]),
                ("Constant", [1, 1, 1, 1, 100]),
            ]
            for calls, stops, covered in zip(counts, [10, 20, 30, 40, 0], [True] * 4 + [False])
        ])
        summary = estimation.summarize_correlations(weekly, minimum_weeks=2).set_index("call_type")

        self.assertEqual(summary["weeks_compared"].tolist(), [4, 4, 4])
        self.assertEqual(summary.loc["Tied", "total_calls"], 7)
        self.assertAlmostEqual(summary.loc["Tied", "spearman_rho"], sqrt(0.9))
        self.assertEqual(summary.loc["Sparse", "weeks_with_calls"], 1)
        self.assertTrue(summary.loc["Sparse", "sparse"])
        self.assertTrue(pd.notna(summary.loc["Sparse", "spearman_rho"]))
        self.assertTrue(pd.isna(summary.loc["Constant", "spearman_rho"]))
        self.assertIn("constant", summary.loc["Constant", "status"])

    # check which call types appear in the plot, their order, and the saved image
    def test_plot_reads_summary_flags_orders_rows_and_exports_png(self):
        summary = pd.DataFrame({
            "call_type": ["Negative", "Sparse", "Positive", cleaning.UNKNOWN_CALL_TYPE, "Undefined"],
            "spearman_rho": [-0.3, 0.9, 0.2, 0.6, float("nan")],
            "weeks_with_calls": [20, 4, 21, 22, 22],
            "weeks_compared": 30,
            "sparse": [False, True, False, False, False],
        })

        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "summary.csv"
            png_path = Path(directory) / "figures" / "correlations.png"
            summary.to_csv(csv_path, index=False)
            figure = plotting.plot_call_type_correlations(pd.read_csv(csv_path), save_path=png_path)
            self.addCleanup(plt.close, figure)

            axis = figure.axes[0]
            self.assertEqual([label.get_text() for label in axis.get_yticklabels()], ["Positive", "Negative"])
            self.assertEqual([text.get_text() for text in axis.texts], ["Weeks with calls", "21", "20"])
            self.assertEqual(list(axis.lines[0].get_xdata()), [0, 0])
            self.assertIn("30 weeks", axis.get_title(loc="left"))
            self.assertGreater(plt.imread(png_path).size, 0)