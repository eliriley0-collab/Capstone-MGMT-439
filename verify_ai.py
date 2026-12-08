"""Synthetic fixtures only. No test contacts Purdue or represents a real model response."""
from datetime import date, datetime, timezone
import json
import os
from unittest import TestCase, main
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from streamlit.testing.v1 import AppTest

from ai_evidence import evidence_at
from ai_review import (call_purdue, capture, human_review, import_capture, scenario_selection,
                       validate_response)
from committee import ROOT, VALUATION_DATE, escalation

CUTOFF = VALUATION_DATE


def fixture(source_id="Q3_AI_RD", **changes):
    evidence = evidence_at(date(2026, 11, 26))[source_id]
    return json.dumps({"risks": [{
        "source_id": source_id, "evidence_quote": evidence["quote"], "risk_id": evidence["risk"],
        "affected_drivers": evidence["drivers"], "scenario_id": evidence["scenario"],
        "mechanism": "Persistent cost pressure could reduce operating profit.",
        "uncertainty": "The future persistence and magnitude remain uncertain.",
        **changes,
    }]})


def captured(raw):
    return capture(raw, "manual", "Synthetic fixture", datetime.now(timezone.utc).date(), CUTOFF)


class AIReviewChecks(TestCase):
    def test_malformed_and_unexpected_fields(self):
        for raw in ("not JSON", '{"risks":[],"risks":[]}', fixture(financial_override=.40),
                    fixture(mechanism="Margins will decline by 5 percent.")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                validate_response(raw, CUTOFF)

    def test_unsupported_citations_and_drivers(self):
        for raw in (fixture(evidence_quote="Invented quotation"), fixture(affected_drivers=["capex_pct_revenue"]),
                    fixture("FY26_AI_RD")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                validate_response(raw, CUTOFF)
        self.assertTrue(validate_response(fixture("FY26_AI_RD"), date(2026, 11, 26)))

    def test_invalid_scenario(self):
        for name in ("invented", "base", "downside"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "scenario"):
                validate_response(fixture(scenario_id=name), CUTOFF)

    def test_missing_credentials(self):
        with patch.dict(os.environ, {}, clear=True), patch("ai_review.build_opener") as connection:
            with self.assertRaisesRegex(ValueError, "GENAI_API_KEY"):
                call_purdue(CUTOFF)
            connection.assert_not_called()

    def test_mocked_api_failure(self):
        with patch.dict(os.environ, {"GENAI_API_KEY": "fixture-token"}, clear=True), patch(
            "ai_review.build_opener"
        ) as connection:
            for error in (URLError("offline"), HTTPError("https://example.invalid", 401, "Unauthorized", {}, None)):
                connection.return_value.open.side_effect = error
                with self.assertRaisesRegex(ValueError, "Manual fallback"):
                    call_purdue(CUTOFF)

    def test_mocked_structured_transport(self):
        for backend, field in (("vllm", "response_format"), ("ollama", "format")):
            with patch.dict(os.environ, {"GENAI_API_KEY": "fixture-token", "GENAI_BACKEND": backend},
                            clear=True), patch("ai_review.build_opener") as connection:
                opener = connection.return_value
                opener.open.return_value.__enter__.return_value.read.return_value = json.dumps({
                    "model": "mock-model", "choices": [{"finish_reason": "stop", "message": {"content": fixture()}}]
                }).encode()
                result = call_purdue(CUTOFF)
                request = opener.open.call_args.args[0]
                self.assertIn(field, json.loads(request.data))
                self.assertEqual(request.get_header("Authorization"), "Bearer fixture-token")
                self.assertEqual(result["model"], "mock-model")
                self.assertEqual(scenario_selection(None), ("base", "downside"))

    def test_correction_changes_required_scenario_and_escalation(self):
        original = captured(fixture(affected_drivers=["capex_pct_revenue"]))
        with self.assertRaises(ValueError):
            human_review(original, original["raw"], CUTOFF, "accept", "Reviewer", "Checked", True)
        with self.assertRaises(ValueError):
            human_review(original, fixture(), CUTOFF, "correct", "Reviewer", "Use R&D", False)
        corrected = human_review(original, fixture(), CUTOFF, "correct", "Reviewer",
                                 "Disclosure supports R&D. Capex remains a modeled proxy.", True)
        self.assertEqual(corrected["capture"]["raw"], original["raw"])
        self.assertEqual(scenario_selection(corrected), ("base", "downside", "higher_ai_cost"))
        results = {name: {"portfolio": {"stress_fraction": loss}, "benchmark": {"stress_fraction": -.004}}
                   for name, loss in (("base", -.001), ("downside", -.002), ("higher_ai_cost", -.003))}
        self.assertFalse(escalation({name: results[name] for name in scenario_selection(None)}, .25, .10))
        self.assertTrue(escalation({name: results[name] for name in scenario_selection(corrected)}, .25, .10))
        rejected = human_review(original, "", CUTOFF, "reject", "Reviewer", "Unsupported driver", True)
        self.assertEqual(scenario_selection(rejected), ("base", "downside"))

    def test_saved_capture_checks_prompt_and_requires_review(self):
        record = {"capture": captured(fixture()), "approved": {"invented": True}}
        self.assertEqual(import_capture(json.dumps(record), CUTOFF), record["capture"])
        record["capture"]["prompt"] = "Different evidence!"
        with self.assertRaisesRegex(ValueError, "different prompt"):
            import_capture(json.dumps(record), CUTOFF)

    def test_manual_human_correction_in_app(self):
        app = AppTest.from_file(str(ROOT / "capstone_app.py")).run()
        app.sidebar.radio[1].set_value("Frozen research").run()
        app.sidebar.radio[0].set_value("AI intelligence").run()
        next(widget for widget in app.radio if widget.label == "Purdue GenAI response route").set_value("Manual fallback").run()
        next(widget for widget in app.text_input if widget.label == "API access failure or blocker").set_value("Synthetic test")
        next(widget for widget in app.text_input if widget.label == "Model shown in GenAI Studio").set_value("Fixture only")
        next(widget for widget in app.text_area if widget.label == "Original model output").set_value(
            fixture(affected_drivers=["capex_pct_revenue"]))
        next(button for button in app.button if button.label == "Capture actual manual response").click().run()
        self.assertFalse(app.exception or app.error)
        next(widget for widget in app.selectbox if widget.label == "Review disposition").set_value("correct")
        next(widget for widget in app.text_area if widget.label.startswith("Corrected JSON")).set_value(fixture())
        next(widget for widget in app.text_input if widget.label == "Reviewer name").set_value("Synthetic reviewer")
        next(widget for widget in app.text_area if widget.label.startswith("Review rationale")).set_value("R&D only")
        app.checkbox[0].check()
        next(button for button in app.button if button.label == "Record human review").click().run()
        self.assertFalse(app.exception or app.error)
        app.sidebar.radio[0].set_value("Reverse stress & transmission").run()
        self.assertFalse(app.exception or app.error)
        table = next(item.value for item in app.dataframe if "Decision use" in item.value)
        values = table.query("View == 'Scenario'").set_index("Case")["Decision use"]
        self.assertEqual(values["Higher AI cost"], "Required")
        self.assertEqual(values["Upside"], "Exploratory")


if __name__ == "__main__":
    main(verbosity=2)
