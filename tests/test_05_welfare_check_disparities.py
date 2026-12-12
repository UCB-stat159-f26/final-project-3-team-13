"""Tests for the welfare check disparities analysis."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._05_welfare_check_disparities import (
    welfare_check_cleaning as cleaning,
    welfare_check_estimation as estimation,
    welfare_check_plotting as plotting,
)


def welfare_record(stop_id, person_num=1, **overrides):
    """Build a person-stop record with defaults for a Berkeley welfare check."""
    record = {
        "LEA_Record_ID": stop_id, "PersonNum": person_num,
        "City": "BERKELEY", "WelfareWellnessCheck": "Y",
        "StopDate": "01/02/2024", "StopDuration": 10,
        "PerceivedEthnicity": "Black/African American",
        "PerceivedPersonUnhoused": "Y", "PerceivedDisability": None,
        "ResultOfStop": "No action",
    }
    record.update(overrides)
    return record


class WelfareCheckTests(unittest.TestCase):
    # preserve separate people, remove exact copies and reject conflicting keys
    def test_eligibility_and_person_stop_keys(self):
        shared = welfare_record("shared")
        raw = pd.DataFrame([
            shared, shared.copy(), welfare_record("shared", person_num=2),
            welfare_record("conflict"), welfare_record("conflict", StopDuration=20),
            welfare_record(""), welfare_record("missing_person", person_num=None),
            welfare_record("outside", City="OAKLAND"),
            welfare_record("other_stop", WelfareWellnessCheck="N"),
        ])
        cleaned, audit = cleaning.clean_welfare_checks(raw)
        self.assertEqual(list(zip(cleaned.LEA_Record_ID, cleaned.PersonNum)),
                         [("shared", 1), ("shared", 2)])
        self.assertEqual(audit["Person-stop records"].tolist(), [9, 6, 4, 3, 2])
        self.assertEqual(audit.iloc[-1]["Distinct stops"], 1)
        self.assertEqual(len(raw), 9)
        self.assertNotIn("Arrest", raw.columns)

    # distinguish multiple recorded outcomes from missing lists and blank disability labels
    def test_outcome_indicators_and_duration_cleaning(self):
        raw = pd.DataFrame([
            welfare_record("multiple", ResultOfStop="Custodial arrest without warrant| Psychiatric hold (W&I Code 5150 or 5585.20)", PerceivedDisability="Mental health condition"),
            welfare_record("transport", ResultOfStop="Noncriminal transport or caretaking transport (including transport by officer| ambulance or other agency)", StopDuration="25"),
            welfare_record("unknown", ResultOfStop=" | ", StopDuration=-1, PerceivedDisability=" "),
            welfare_record("missing", ResultOfStop=None, StopDuration="invalid", StopDate="invalid"),
            welfare_record("no_action"),
        ])
        cleaned, _ = cleaning.clean_welfare_checks(raw)
        rows = cleaned.set_index("LEA_Record_ID")
        self.assertTrue(rows.loc["multiple", "Arrest"])
        self.assertTrue(rows.loc["multiple", "PsychiatricHold"])
        self.assertTrue(rows.loc["multiple", "DisabilityRecorded"])
        self.assertTrue(rows.loc["transport", "Transport"])
        self.assertEqual(rows.loc["transport", "StopDuration"], 25)
        self.assertTrue(rows.loc["no_action", "NoAction"])
        self.assertFalse(rows.loc["no_action", "Arrest"])
        self.assertFalse(rows.loc["unknown", "DisabilityRecorded"])
        self.assertTrue(rows.loc[["unknown", "missing"], list(cleaning.OUTCOMES)].isna().all().all())
        self.assertTrue(pd.isna(rows.loc["unknown", "StopDuration"]))
        self.assertTrue(pd.isna(rows.loc["missing", "StopDate"]))

    # unknown outcomes do not contribute to the rate denominator
    def test_rates_and_duration_summaries(self):
        raw = pd.DataFrame([
            welfare_record("a", ResultOfStop="Custodial arrest without warrant", StopDuration=10),
            welfare_record("b", StopDuration=30),
            welfare_record("c", ResultOfStop=None, StopDuration=None),
            welfare_record("d", ResultOfStop=None, PerceivedEthnicity="White"),
        ])
        cleaned, _ = cleaning.clean_welfare_checks(raw)
        rates = estimation.summarize_outcome_rates(cleaned, "PerceivedEthnicity").set_index(["PerceivedEthnicity", "outcome"])
        arrest = rates.loc[("Black/African American", "Arrest")]
        self.assertEqual((arrest["count"], arrest.eligible), (1, 2))
        self.assertAlmostEqual(arrest.rate_pct, 50)
        self.assertTrue(arrest.sparse_cell)
        unknown = rates.loc[("White", "Arrest")]
        self.assertEqual(unknown.eligible, 0)
        self.assertTrue(pd.isna(unknown.rate_pct))
        self.assertFalse(unknown.sparse_cell)
        duration = estimation.summarize_duration(cleaned, "PerceivedEthnicity").set_index("PerceivedEthnicity")
        self.assertEqual(duration.loc["Black/African American", "count"], 2)
        self.assertAlmostEqual(duration.loc["Black/African American", "median"], 20)

    # compare hand-calculable test statistics and check insufficient groups
    def test_group_difference_statistics(self):
        raw = pd.DataFrame([
            welfare_record(str(i), PerceivedEthnicity=group, PerceivedPersonUnhoused=housing,
                           ResultOfStop=outcome, StopDuration=duration)
            for i, (group, housing, outcome, duration) in enumerate([
                ("A", "Y", "Custodial arrest", 10), ("A", "Y", "Custodial arrest", 20),
                ("B", "N", "No action", 30), ("B", "N", "No action", 40),
            ])
        ])
        cleaned, _ = cleaning.clean_welfare_checks(raw)
        results, expected = estimation.test_group_differences(cleaned, minimum_records=2)
        self.assertAlmostEqual(results.iloc[0].statistic, 1.0)
        self.assertAlmostEqual(results.iloc[1].statistic, 2.4)
        self.assertTrue((expected == 1).all().all())
        self.assertIn("Sparse", results.iloc[0].status)
        unavailable, _ = estimation.test_group_differences(cleaned.iloc[:1], minimum_records=2)
        self.assertTrue(unavailable.status.str.startswith("Undefined").all())

    # verify both plot functions return figures and create their output directories
    def test_figures_export_and_labels(self):
        cleaned, _ = cleaning.clean_welfare_checks(pd.DataFrame([
            welfare_record("a"), welfare_record("b", PerceivedEthnicity="White", StopDuration=20),
        ]))
        rates = estimation.summarize_outcome_rates(cleaned, "PerceivedEthnicity")
        with TemporaryDirectory() as directory:
            outcome_path = Path(directory) / "figures" / "outcomes.png"
            duration_path = Path(directory) / "figures" / "duration.png"
            outcome = plotting.plot_outcome_rates(rates, "PerceivedEthnicity", save_path=outcome_path)
            self.addCleanup(plt.close, outcome)
            duration = plotting.plot_duration_distributions(cleaned, "PerceivedEthnicity", save_path=duration_path)
            self.addCleanup(plt.close, duration)
            self.assertEqual([t.get_text() for t in outcome.axes[0].get_xticklabels()], list(cleaning.OUTCOMES))
            self.assertEqual(duration.axes[0].get_xlabel(), "Duration (minutes)")
            for path in (outcome_path, duration_path):
                self.assertGreater(plt.imread(path).size, 0)


if __name__ == "__main__":
    unittest.main()
