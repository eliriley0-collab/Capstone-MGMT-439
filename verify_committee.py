"""Smoke the actual Streamlit navigation and test the prospective decision boundary."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import committee
from apple import valuation_cases
from apple_inputs import notebook_inputs


class CommitteeChecks(TestCase):
    def test_all_sections_and_synthetic_mode(self):
        app = AppTest.from_file(str(committee.ROOT / "capstone_app.py")).run()
        for section in app.sidebar.radio[0].options:
            app.sidebar.radio[0].set_value(section).run()
            if section == "Integrated Stress Analysis":
                app.date_input[0].set_value(committee.REVIEW_DATE).run()
            self.assertFalse(app.exception, section)
            self.assertFalse(app.error, section)
            self.assertIn(section, [header.value for header in app.header])
            if section == "Integrated Stress Analysis":
                self.assertIn("Draft outcome: escalate to committee review", [w.value for w in app.warning])
                self.assertEqual(app.dataframe[0].value.loc[0, "Pilot USD"], "-270.78")
                app.number_input[0].set_value(.50).run()
                self.assertIn("Draft outcome: thresholds not met in the displayed scenarios.",
                              [item.value for item in app.info])
                app.date_input[0].set_value(date(2025, 10, 31)).run()
                self.assertIn("Analysis withheld", app.error[0].value)
                self.assertFalse(app.dataframe)
            if section == "Portfolio Analysis":
                next(widget for widget in app.radio if widget.label == "Evidence mode").set_value(
                    "Synthetic optimizer demo").run()
                self.assertFalse(app.exception or app.error)
                self.assertIn("Synthetic demonstration", app.warning[0].value)

    def test_stress_uses_computed_values(self):
        inputs = notebook_inputs()
        cases = valuation_cases(inputs)
        reports = committee.prospective_report(
            cases, inputs.market_price, committee.reviewed_snapshot("visible-output.json"),
            committee.reviewed_snapshot("holdings.json"), committee.REVIEW_DATE)
        for name, case in cases.items():
            self.assertEqual(reports[name]["scenario_value_usd"], case["per_share"])

    def test_rejects_wrong_reference_price_and_stale_holdings(self):
        inputs = notebook_inputs()
        cases = valuation_cases(inputs)
        history = committee.reviewed_snapshot("visible-output.json")
        holdings = committee.reviewed_snapshot("holdings.json")
        with self.assertRaisesRegex(ValueError, "verified September 24"):
            committee.prospective_report(cases, 335.66, history, holdings, committee.REVIEW_DATE)
        with self.assertRaisesRegex(ValueError, "stale holdings"):
            committee.prospective_report(cases, inputs.market_price, history, holdings, date(2026, 11, 30))

    def test_missing_and_altered_snapshot(self):
        with TemporaryDirectory() as folder, patch.object(committee, "ROOT", Path(folder)):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                committee.reviewed_snapshot("holdings.json")
            (Path(folder) / "holdings.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "differs"):
                committee.reviewed_snapshot("holdings.json")

    def test_relative_policy_and_inclusive_limits(self):
        reports = {"case": {"portfolio": {"stress_fraction": -.0025},
                            "benchmark": {"stress_fraction": 0}}}
        triggers = committee.escalation(reports, .25, .10)
        self.assertEqual(len(triggers), 2)
        self.assertEqual(committee.escalation(reports, .50, .50), [])


if __name__ == "__main__":
    main(verbosity=2)
