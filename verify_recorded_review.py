"""Smoke-test the genuine Purdue replay against the preserved outcome evidence."""
import json
from unittest import TestCase, main

from streamlit.testing.v1 import AppTest

from committee import ROOT


class RecordedReviewChecks(TestCase):
    def test_frozen_app_replays_the_recorded_review_and_outcome(self):
        comparison = json.loads((ROOT / "evidence/phase3a-outcome-comparison.json").read_text())
        app = AppTest.from_file(str(ROOT / "capstone_app.py")).run()
        app.sidebar.radio[1].set_value("Frozen research").run()
        app.sidebar.radio[0].set_value("AI intelligence").run()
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
        app.sidebar.radio[0].set_value("Command center").run()
        self.assertIn("Required cases · Base, Downside", [item.value for item in app.caption])
        self.assertFalse(app.exception or app.error)


if __name__ == "__main__":
    main(verbosity=2)
