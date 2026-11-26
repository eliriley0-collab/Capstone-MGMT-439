"""Replay Elijah Riley's frozen qualified approval against the original evidence."""
import json

from ai_review import import_capture, validate_response
from committee import (DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP, MAX_HOLDINGS_AGE,
                       VALUATION_DATE, reviewed_snapshot)

ORIGINAL_CAPTURE = "evidence/purdue-live-frozen-20261126T183448Z.json"
RECORDED_REVIEW = "evidence/phase3a-qualified-review.json"


def load_recorded_review(cutoff):
    if cutoff != VALUATION_DATE:
        raise ValueError("The recorded Phase 3A review applies only to the frozen research cutoff.")
    approval = reviewed_snapshot(RECORDED_REVIEW)
    original = reviewed_snapshot(ORIGINAL_CAPTURE)
    captured = import_capture(json.dumps(original), cutoff)
    review = approval["review"]
    policy = {"status": "student-approved experimental", "absolute_loss_pct": DRAFT_LOSS_LIMIT_PCT,
              "relative_underperformance_pp": DRAFT_RELATIVE_LIMIT_PP,
              "holdings_freshness_days": MAX_HOLDINGS_AGE}
    if (review["capture"] != captured or review["disposition"] != "approve with qualifications"
            or approval["policy"] != policy or review["approved"] != validate_response(captured["raw"], cutoff)):
        raise ValueError("Recorded approval does not match the frozen response or experimental policy.")
    return review
