"""Tests for the 03_stop_search_disparities functions"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._03_stop_search_disparities import (
    stop_search_cleaning as cleaning,
    stop_search_estimation as estimation,
    stop_search_plotting as plotting,
)


def stop_record(stop_id, person_num=1, action="None", **overrides):
    """Build a source record and override the fields relevant to the test."""
    record = {
        "LEA_Record_ID": stop_id,
        "PersonNum": person_num,
        "StopDate": "01/02/2024",
        "City": "BERKELEY",
        "TypeOfStopDesc": "Vehicular Stop",
        "TrafficViolationType": "Moving violation",
        "PerceivedEthnicity": "Black/African American",
        "NonForceActionsTaken": action,
    }
    record.update(overrides)
    return record


class StopSearchTests(unittest.TestCase):
    # check which records are kept and what counts as a search
    def test_eligibility_and_search_outcomes(self):
        records = pd.DataFrame([
            stop_record(
                "performed", action="Asked for consent to search person | Search of person was conducted "
            ),
            stop_record("consent", action="Asked for consent to search person"),
            stop_record("property", action="Search of property was conducted"),
            stop_record("not_exact", action="Search of person was conducted later"),
            stop_record("recorded_none"),
            stop_record("unknown", action=" | "),
            stop_record("missing_action", action=None),
            stop_record("missing_group", PerceivedEthnicity=" "),
            stop_record("other_city", City="OAKLAND"),
            stop_record("pedestrian", TypeOfStopDesc="Pedestrian Stop"),
        ])

        cleaned, _ = cleaning.clean_stop_data(records)

        self.assertEqual(cleaned.set_index("LEA_Record_ID")["searched_person"].to_dict(), {
            "performed": True,
            "consent": False,
            "property": False,
            "not_exact": False,
            "recorded_none": False,
        })

    # keep separate people at one stop and check how duplicates are counted
    def test_person_stop_keys_and_cleaning_audit(self):
        exact_record = stop_record("shared_stop")
        records = pd.DataFrame([
            exact_record,
            exact_record.copy(),
            stop_record("shared_stop", person_num=2),
            stop_record("conflict"),
            stop_record("conflict", action="Search of person was conducted"),
            stop_record(""),
            stop_record("missing_person", person_num=None),
        ])

        cleaned, audit_inputs = cleaning.clean_stop_data(records)
        report = cleaning.summarize_cleaning(cleaned, audit_inputs)

        keys = list(zip(cleaned["LEA_Record_ID"], cleaned["PersonNum"]))
        self.assertEqual(keys, [("shared_stop", 1), ("shared_stop", 2)])
        checks = report["checks"].set_index("Check")["Count"]
        self.assertEqual(checks["Exact copies removed"], 1)
        self.assertEqual(checks["Conflicting keys excluded"], 1)
        self.assertEqual(checks["Person-stop records with an incomplete key"], 2)

    # check that stops without a violation category count only in the overall rate
    def test_rates_include_uncategorized_stops_only_in_overall(self):
        records = pd.DataFrame([
            stop_record("moving", action="Search of person was conducted"),
            stop_record("equipment", TrafficViolationType="Equipment violation"),
            stop_record("uncategorized", TrafficViolationType=""),
        ])
        cleaned, audit_inputs = cleaning.clean_stop_data(records)
        rates = estimation.summarize_search_rates(cleaned).set_index(
            ["TrafficViolationType", "PerceivedEthnicity"]
        )

        group = "Black/African American"
        overall = rates.loc[(estimation.ALL_VEHICLE_STOPS, group)]
        moving = rates.loc[("Moving violation", group)]
        equipment = rates.loc[("Equipment violation", group)]
        non_moving = rates.loc[("Non-moving violation including registration", group)]
        self.assertEqual((overall.searched, overall.eligible), (1, 3))
        self.assertAlmostEqual(overall.rate_pct, 100 / 3)
        self.assertEqual(moving.rate_pct, 100)
        self.assertEqual((equipment.eligible, equipment.rate_pct, equipment.zero_search_cell), (1, 0, True))
        self.assertEqual((non_moving.eligible, non_moving.zero_search_cell), (0, False))
        self.assertTrue(pd.isna(non_moving.rate_pct))
        report = cleaning.summarize_cleaning(cleaned, audit_inputs)
        self.assertEqual(report["breakdown_counts"]["Person-stop records"].tolist(), [3, 2, 1])

    # check the four panels, the caption, and the saved image
    def test_figure_exports_four_panels_and_caption(self):
        cleaned = pd.DataFrame({
            "TrafficViolationType": ["Moving violation"] * 3,
            "PerceivedEthnicity": ["Black/African American", "White", "White"],
            "searched_person": [True, True, False],
        })
        rates = estimation.summarize_search_rates(cleaned)

        with TemporaryDirectory() as directory:
            png = Path(directory) / "figures" / "rates.png"
            fig = plotting.plot_search_rates(rates, save_path=png)
            self.addCleanup(plt.close, fig)

            self.assertEqual([ax.get_title() for ax in fig.axes], [
                "All Berkeley vehicle stops", "Moving", "Equipment",
                "Non-moving (incl. registration)",
            ])
            footer = " ".join(" ".join(text.get_text() for text in fig.texts).split())
            self.assertIn("100.00% of eligible person-stop records", footer)
            self.assertIn("50.00% for people perceived as White", footer)
            self.assertIn("about 2 times as high", footer)
            self.assertGreater(plt.imread(png).size, 0)