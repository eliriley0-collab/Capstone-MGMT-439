"""Smoke the actual Streamlit navigation and test the prospective decision boundary."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import committee
from aegis_report import committee_report
from aegis_risk import reverse_stress, scenario_reports
from apple import valuation_cases
from apple_inputs import notebook_inputs


class CommitteeChecks(TestCase):
    def test_all_sections_and_synthetic_mode(self):
        app = AppTest.from_file(str(committee.ROOT / "capstone_app.py")).run()
        sections = {
            "Overview": "Portfolio overview", "Research": "Apple valuation",
            "Portfolio": "Portfolio performance", "Intelligence": "Disclosure intelligence",
            "Validation": "Validation",
        }
        for section, heading in sections.items():
            app.button(key=f"mainnav:{section}").click().run()
            self.assertFalse(app.exception or app.error, section)
            self.assertIn(heading, [title.value for title in app.title])
        app.button(key="mainnav:Portfolio").click().run()
        next(widget for widget in app.selectbox if widget.label == "Portfolio dataset").set_value(
            "Synthetic optimizer demo").run()
        self.assertFalse(app.exception or app.error)
        self.assertIn("Synthetic demonstration", app.warning[0].value)

    def test_download_uses_selected_assumptions_and_excludes_stale_results(self):
        app = AppTest.from_file(str(committee.ROOT / "capstone_app.py")).run()
        app.button(key="mainnav:Research").click().run()
        app.button(key="researchnav:Reverse stress").click().run()
        app.slider[0].set_value(35.0)
        app.number_input[0].set_value(.26)
        app.checkbox[0].set_value(True).run()
        app.slider[1].set_value(6)
        with patch("aegis_ui.committee_report", wraps=committee_report) as build:
            app.run()
            self.assertFalse(app.error or app.exception)
            self.assertEqual(len(app.get("download_button")), 1)
            report = committee_report(**build.call_args.kwargs)
            for phrase in ("products_gross_margin: 0.35", "0.26% ($260.00)", "VOO 6.00%",
                           "BIL 94.00%", "$124.38", "Disclosure cutoff: 2026-09-24",
                           "approve with qualifications", "Limitations"):
                self.assertIn(phrase, report)
            app.button(key="mainnav:Overview").click().run()
            with patch("aegis_ui.date") as clock:
                clock.today.return_value = date(2026, 12, 8)
                clock.fromisoformat.side_effect = date.fromisoformat
                app.selectbox(key="monitor_mode").set_value("Current monitoring").run()
            report = committee_report(**build.call_args.kwargs)
            self.assertIn("Draft signal: Withheld", report)
            self.assertIn("stale holdings", report)
            self.assertNotIn("-270.78", report)
            self.assertIn("Human review: pending", report)

    def test_risk_lab_controls_and_stale_data_gate(self):
        app = AppTest.from_file(str(committee.ROOT / "capstone_app.py")).run()
        app.button(key="mainnav:Research").click().run()
        app.button(key="researchnav:Reverse stress").click().run()
        self.assertFalse(app.error or app.exception)
        self.assertEqual(app.metric[0].value, "$108.94702703")
        self.assertEqual(app.metric[1].value, "$21.44")
        app.slider[0].set_value(35.0).run()
        self.assertEqual(app.metric[4].value, "$124.38")
        self.assertEqual(app.metric[7].value, "Escalate")
        app.number_input[0].set_value(.50).run()
        self.assertEqual(app.metric[7].value, "No trigger")
        app.checkbox[0].set_value(True).run()
        app.slider[1].set_value(0).run()
        self.assertEqual(app.metric[0].value, "Unreachable")
        with patch("aegis_ui.date") as clock:
            clock.today.return_value = date(2026, 12, 8)
            clock.fromisoformat.side_effect = date.fromisoformat
            app.selectbox(key="monitor_mode").set_value("Current monitoring").run()
        self.assertIn("stale holdings", app.error[0].value)
        self.assertFalse(app.dataframe or app.metric)

    def test_reverse_trigger_matches_forward_monitor(self):
        inputs = notebook_inputs()
        cases = valuation_cases(inputs)
        history = committee.reviewed_snapshot("visible-output.json")
        holdings = committee.reviewed_snapshot("holdings.json")
        reports = scenario_reports(cases, inputs.market_price, history, holdings, committee.REVIEW_DATE)
        budget = reverse_stress(reports["base"], .25)
        self.assertAlmostEqual(budget.breach_price, 108.94702702702703)
        cases["base"]["per_share"] = budget.breach_price
        forward = scenario_reports(cases, inputs.market_price, history, holdings, committee.REVIEW_DATE)
        self.assertAlmostEqual(forward["base"]["portfolio"]["stress_usd"], -250)
        self.assertAlmostEqual(reverse_stress(forward["base"], .25).remaining_usd, 0)
        self.assertEqual(reverse_stress(forward["base"], .37).breach_price, 0)
        self.assertIsNone(reverse_stress(forward["base"], .50).breach_price)
        with self.assertRaisesRegex(ValueError, "stale holdings"):
            scenario_reports(cases, inputs.market_price, history, holdings, date(2026, 11, 30), 0)
        with self.assertRaisesRegex(ValueError, "at least 5% BIL"):
            scenario_reports(cases, inputs.market_price, history, holdings, committee.REVIEW_DATE, .96)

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
