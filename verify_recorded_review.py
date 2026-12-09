"""Smoke-test the genuine Purdue replay against the preserved outcome evidence."""
import json
from unittest import TestCase, main
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from committee import ROOT


class RecordedReviewChecks(TestCase):
    def test_frozen_app_replays_the_recorded_review_and_outcome(self):
        comparison = json.loads((ROOT / "evidence/phase3a-outcome-comparison.json").read_text())
        app = AppTest.from_file(str(ROOT / "capstone_app.py")).run()
        overview = " ".join(item.value for item in app.markdown)
        for phrase in ("$250.00 limit", "$20.78 over limit", "Modeled Apple value", "119.35 USD/share",
                       "Modeled pilot gain/loss", "-238.54 USD", "added after review",
                       "Verified filing excerpt", "2026-07-31"):
            self.assertIn(phrase, overview)
        with patch("aegis_ui.scenario_reports", side_effect=ValueError("stale holdings")):
            app.run()
            blocked = " ".join(item.value for item in app.markdown)
            self.assertIn("Modeled pilot gain/loss** · Withheld", blocked)
            self.assertNotIn("-238.54 USD", blocked)
        app.run()
        app.button(key="mainnav:Intelligence").click().run()
        self.assertFalse(app.error or app.exception)
        paragraphs = " ".join(item.value for item in app.markdown)
        self.assertIn("Before approval **Base, Downside**", paragraphs)
        self.assertIn("With selected review **Base, Downside, Higher AI cost**", paragraphs)
        self.assertIn("pilot P&L -238.54 USD", paragraphs)
        for stage in comparison.values():
            if isinstance(stage, dict) and "trigger_reasons" in stage:
                self.assertIn(stage["trigger_reasons"][0], paragraphs)
        self.assertIn("**Before approval · Escalate**", paragraphs)
        self.assertIn("**With selected review · Escalate**", paragraphs)
        next(r for r in app.radio if r.label == "Purdue GenAI response route").set_value("Saved response").run()
        app.button(key="mainnav:Overview").click().run()
        self.assertTrue(any(item.value.startswith("Required cases · Base, Downside.") for item in app.caption))
        self.assertFalse(app.exception or app.error)


if __name__ == "__main__":
    main(verbosity=2)
