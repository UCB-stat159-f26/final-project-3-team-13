"""Tests for notebook 01's use-of-force analysis."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src._01_race_and_use_of_force import (
    use_force_plotting as plotting,
    use_of_force_cleaning as cleaning,
    use_of_force_estimation as estimation,
)


def force_record(force_id, subject="S1", reason="Resisting Arrest",
                 level="Level 1", race="Black", city="Berkeley"):
    return {
        cleaning.INCIDENT_ID: "I1",
        cleaning.FORCE_ID: force_id,
        cleaning.SUBJECT_ID: subject,
        cleaning.REASON: reason,
        cleaning.LEVEL: level,
        cleaning.RACE: race,
        "City": city,
    }


class UseOfForceTests(unittest.TestCase):
    # check which uses and pairs survive cleaning and how each exclusion is counted
    def test_cleaning_eligibility_and_audit(self):
        raw = pd.DataFrame([
            force_record(" F1 ", city=" bErKeLeY "),
            force_record("F2", city="Oakland"),
            force_record("F3", level="Unclassified"),
            force_record(" "),
            force_record("F4", subject=" "),
            force_record("F5", race="Unknown"),
            force_record("F6", reason="Not reported"),
        ])
        uses, pairs, audit, checks = cleaning.clean_force_data(raw)
        self.assertCountEqual(uses[cleaning.FORCE_ID], ["F1", "F4", "F5"])
        self.assertCountEqual(pairs[cleaning.FORCE_ID], ["F1", "F6"])
        self.assertEqual(audit.set_index("Stage")["Count"].to_dict(), {
            "Source records": 7,
            "Records located in Berkeley": 6,
            "Records with classified force levels": 5,
            "Distinct classified uses": 4,
            "Distinct classified uses with known reason": 3,
            "Distinct classified subject-use pairs": 3,
            "Subject-use pairs with known race": 2,
            "Subject-use pairs with known race and reason": 1,
        })
        self.assertEqual(checks.set_index("Check")["Count"].to_dict(), {
            "Distinct source incidents": 1,
            "Distinct source subject incident IDs": 1,
            "Classified rows missing force ID": 1,
            "Classified rows missing subject ID": 1,
            "Excluded conflicting force IDs": 0,
            "Excluded conflicting subject-use keys": 0,
            "Pairs excluded for missing or unknown race": 1,
        })

    # expect an error when no berkeley record has a classified force level
    def test_no_classified_berkeley_records(self):
        raw = pd.DataFrame([force_record("F1", level="Unclassified"),
                            force_record("F2", city="Oakland")])
        with self.assertRaisesRegex(ValueError, "No classified Berkeley records"):
            cleaning.clean_force_data(raw)

    # count each subject once per use and drop only the pair with conflicting race records
    def test_duplicates_and_conflicts_at_each_unit(self):
        raw = pd.DataFrame([force_record("F1"), force_record("F1"),
                            force_record("F1", subject="S2")])
        uses, pairs, _, _ = cleaning.clean_force_data(raw)
        self.assertEqual(uses[cleaning.FORCE_ID].tolist(), ["F1"])
        self.assertCountEqual(pairs[cleaning.SUBJECT_ID], ["S1", "S2"])

        raw.loc[1, cleaning.RACE] = "White"
        uses, pairs, _, checks = cleaning.clean_force_data(raw)
        self.assertEqual(uses[cleaning.FORCE_ID].tolist(), ["F1"])
        self.assertEqual(pairs[cleaning.SUBJECT_ID].tolist(), ["S2"])
        counts = checks.set_index("Check")["Count"]
        self.assertEqual(counts["Excluded conflicting force IDs"], 0)
        self.assertEqual(counts["Excluded conflicting subject-use keys"], 1)

    # check level counts and shares within each reason including levels with zero uses
    def test_force_level_counts_and_percentages(self):
        raw = pd.DataFrame([force_record("1"), force_record("2"),
                            force_record("3", level="Level 3"),
                            force_record("4", reason="Reported as Armed")])
        uses, _, _, _ = cleaning.clean_force_data(raw)
        table = estimation.summarize_force_levels(uses)
        self.assertEqual(table.index.tolist(), ["Resisting Arrest", "Reported as Armed"])
        row = table.loc["Resisting Arrest"]
        self.assertEqual(row["Total"], 3)
        for level, count in zip(cleaning.LEVEL_CODES, [2, 0, 1, 0]):
            with self.subTest(level=level):
                self.assertEqual(row[level], count)
                self.assertAlmostEqual(row[f"{level} (%)"], 100 * count / 3)

    # include unknown reasons in overall force rates and exclude them from armed rates
    def test_race_and_reason_denominators(self):
        raw = pd.DataFrame([
            force_record("1", reason="Reported as Armed", level="Level 3"),
            force_record("2", reason="Perceived as Armed"),
            force_record("3", reason="Unknown", level="Level 4"),
            force_record("4", reason="Reported as Armed", race="Unknown"),
        ])
        _, pairs, _, _ = cleaning.clean_force_data(raw)
        rates = estimation.summarize_upper_force_rates(pairs)
        self.assertEqual(set(rates[cleaning.RACE]), {"Black"})
        by_reason = rates.set_index(cleaning.REASON)
        expected = {"All reported reasons": (2, 3), "Reported as Armed": (1, 1),
                    "Perceived as Armed": (0, 1)}
        self.assertCountEqual(by_reason.index, expected.keys())
        for reason, (upper, eligible) in expected.items():
            with self.subTest(reason=reason):
                row = by_reason.loc[reason]
                self.assertEqual((row["upper_count"], row["eligible"]), (upper, eligible))
                self.assertAlmostEqual(row["rate_pct"], 100 * upper / eligible)
        armed = estimation.summarize_reported_as_armed(pairs)
        self.assertEqual(armed.to_dict("records"), [
            {cleaning.RACE: "Black", "armed_count": 1, "eligible": 2, "rate_pct": 50}
        ])

    # save all three figures and distinguish zero upper force uses from missing records
    def test_figures_and_missing_group_labels(self):
        raw = pd.DataFrame([force_record("1"), force_record("2", race="White",
                            reason="Reported as Armed", level="Level 3")])
        uses, pairs, _, _ = cleaning.clean_force_data(raw)
        with TemporaryDirectory() as directory:
            for name, plot, table in [
                ("levels", plotting.plot_force_levels, estimation.summarize_force_levels(uses)),
                ("rates", plotting.plot_upper_force_rates, estimation.summarize_upper_force_rates(pairs)),
                ("armed", plotting.plot_reported_as_armed, estimation.summarize_reported_as_armed(pairs)),
            ]:
                with self.subTest(plot=name):
                    path = Path(directory) / f"{name}.png"
                    fig = plot(table, save_path=path)
                    self.addCleanup(plt.close, fig)
                    self.assertGreater(path.stat().st_size, 0)
                    if name == "rates":
                        panel = next(ax for ax in fig.axes
                                     if ax.get_title(loc="left") == "Resisting Arrest")
                        self.assertCountEqual([label.get_text() for label in panel.texts],
                                              ["0/1", "No records"])
