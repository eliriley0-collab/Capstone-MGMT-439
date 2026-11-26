"""Smoke-test replay of the recorded student approval with the ordinary baseline."""
import json
from unittest import TestCase, main
from streamlit.testing.v1 import AppTest

from committee import ROOT


class RecordedReviewChecks(TestCase):
    def test_frozen_app_replays_the_recorded_review_and_outcome(self):
        comparison = json.loads((ROOT / "evidence/phase3a-outcome-comparison.json").read_text())
        app = AppTest.from_file(str(ROOT / "capstone_app.py")).run()
        app.sidebar.radio[0].set_value("Integrated Stress Analysis").run()
        table = app.dataframe[0].value
        self.assertEqual(table.to_dict(orient="records"), comparison["before"]["scenario_table"])
        next(r for r in app.radio if r.label == "Response route").set_value("Recorded qualified approval").run()
        self.assertFalse(app.error or app.exception)
        self.assertEqual(app.dataframe[0].value.to_dict(orient="records"), comparison["after"]["scenario_table"])
        self.assertIn(comparison["after"]["committee_outcome"], [w.value for w in app.warning])
        self.assertEqual(comparison["before"]["committee_outcome"], comparison["after"]["committee_outcome"])


if __name__ == "__main__":
    main(verbosity=2)
