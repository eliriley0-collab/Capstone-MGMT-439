"""Disclosure review controls. Records remain session-local unless downloaded."""
from datetime import date
import json

import streamlit as st

from ai_evidence import evidence_at
from recorded_review import load_recorded_review
from ai_review import (call_purdue, capture, capture_id, exact_prompt, human_review,
                       import_capture, validate_response)


RECORDED = "Recorded qualified approval"
DRIVERS = {
    "products_growth": "Products revenue growth",
    "products_gross_margin": "Products gross margin",
    "rd_pct_revenue": "R&D / revenue",
}
RISKS = {"component_pressure": "Component cost and supply pressure", "ai_spending": "AI spending pressure"}


def review_state(cutoff, mode):
    scope = f"{mode}:{cutoff}"
    return scope, st.session_state.setdefault("disclosure_reviews", {}).setdefault(scope, {})


def selected_review(cutoff, mode):
    _, state = review_state(cutoff, mode)
    route = state.get("route", RECORDED if mode == "Frozen research" else "Saved response")
    if route == RECORDED:
        return load_recorded_review(cutoff)
    return state.get(route, {}).get("review")


def findings(result, cutoff, status):
    if not result:
        return
    sources = evidence_at(cutoff)
    for risk in result["risks"]:
        source = sources[risk["source_id"]]
        with st.container(border=True):
            st.write(f"**{RISKS[risk['risk_id']]}** · {status}")
            st.write(risk["mechanism"])
            st.caption("Affected drivers · " + ", ".join(DRIVERS[key] for key in risk["affected_drivers"]))
            st.write(f"Uncertainty · {risk['uncertainty']}")
            st.text(risk["evidence_quote"])
            st.caption(f"[{source['section']}]({source['url']}) · filed {source['filed']}")


def review_panel(cutoff, mode):
    scope, state = review_state(cutoff, mode)
    routes = ["Saved response", "Live Purdue API", "Manual fallback"]
    if mode == "Frozen research":
        routes.insert(0, RECORDED)
    route = st.radio("Purdue GenAI response route", routes, index=routes.index(state.get("route", routes[0])),
                     horizontal=True, key=f"route:{scope}")
    state["route"] = route
    if route == RECORDED:
        review = selected_review(cutoff, mode)
        findings(review["approved"], cutoff, "Approved with qualifications")
        st.caption(f"Student review · {review['reviewer']} · {review['reviewed_at']}")
        st.write(review["rationale"])
        with st.expander("Original Purdue response and exact prompt"):
            st.caption(f"{review['capture']['model']} · {review['capture']['run_date']}")
            st.code(review["capture"]["raw"], language="json")
            st.code(exact_prompt(cutoff), language=None)
        return review
    with st.expander("Purdue GenAI evidence and human review", expanded=True):
        st.caption(f"Evidence cutoff {cutoff}. Interpretations can add a required scenario after human review.")
        for source_id, row in evidence_at(cutoff).items():
            st.markdown(f"**{source_id}** · filed {row['filed']} · [{row['section']}]({row['url']})")
            st.write(row["context"])
            st.text(row["quote"])
        with st.expander("Exact model prompt"):
            st.code(exact_prompt(cutoff), language=None)
        route_key = f"{scope}:{route}"
        try:
            if route == "Live Purdue API":
                if st.button("Call Purdue GenAI Studio", key=f"live:{scope}"):
                    state.pop(route, None)
                    with st.spinner("Requesting a disclosure interpretation…"):
                        state[route] = {"capture": call_purdue(cutoff)}
            elif route == "Manual fallback":
                st.write("If API access fails, run the exact prompt above in GenAI Studio. Paste its complete "
                         "output and record the actual execution metadata.")
                with st.form(f"manual:{scope}"):
                    reason = st.text_input("API access failure or blocker")
                    model = st.text_input("Model shown in GenAI Studio")
                    ran = st.date_input("Actual manual run date", max_value=date.today())
                    raw = st.text_area("Original model output")
                    if st.form_submit_button("Capture actual manual response"):
                        state.pop(route, None)
                        if not reason.strip():
                            raise ValueError("Record why the API route was unavailable.")
                        state[route] = {"capture": capture(raw, "manual", model, ran, cutoff),
                                        "manual_blocker": reason.strip()}
            else:
                saved = st.file_uploader("Load a previously captured review JSON", type=["json"],
                                         key=f"upload:{scope}")
                if st.button("Load saved response", key=f"saved:{scope}"):
                    state.pop(route, None)
                    if saved is None or saved.size > 72_000:
                        raise ValueError("Select a saved JSON record within the size limit.")
                    original = saved.getvalue().decode("utf-8")
                    restored = import_capture(original, cutoff)
                    state[route] = {"capture": restored}
                    original_record = json.loads(original)
                    if restored["origin"] == "manual":
                        blocker = original_record.get("manual_blocker")
                        if not isinstance(blocker, str) or not blocker.strip():
                            state.pop(route)
                            raise ValueError("Saved manual record lacks the API blocker.")
                        state[route]["manual_blocker"] = blocker
                    if original_record.get("approved") and original_record.get("disposition") == "correct":
                        state[route]["previous_correction"] = json.dumps(original_record["approved"], indent=2)
                st.caption("Saved records are user-supplied evidence. Loading makes no network request and requires fresh review.")
        except (ValueError, UnicodeError) as exc:
            st.error(str(exc))
        item = state.get(route)
        if not item:
            return None
        captured = item["capture"]
        origin = "Imported saved" if route == "Saved response" else "Captured"
        st.caption(f"{origin} · original route {captured['origin']} · {captured['model']} · {captured['run_date']}")
        st.code(captured["raw"], language="json")
        draft = None
        try:
            draft = validate_response(captured["raw"], cutoff)
            st.info("Original response passed structural and citation checks. Verify its interpretation against the filing.")
        except ValueError as exc:
            st.warning(f"Original response rejected by validation: {exc}")
        review_key = f"{route_key}:{capture_id(captured)}"
        with st.form(f"review:{review_key}"):
            disposition = st.selectbox("Review disposition", ("accept", "approve with qualifications", "correct", "reject"))
            candidate = st.text_area("Corrected JSON (used only for correct)",
                                     value=item.get("previous_correction", captured["raw"]))
            reviewer = st.text_input("Reviewer name")
            rationale = st.text_area("Review rationale and any correction")
            confirmed = st.checkbox("I compared the claims, drivers and uncertainties with the cited disclosures.")
            if st.form_submit_button("Record human review"):
                item.pop("review", None)
                try:
                    item["review"] = human_review(captured, candidate if disposition == "correct" else captured["raw"],
                                                  cutoff, disposition, reviewer, rationale, confirmed)
                except ValueError as exc:
                    st.error(str(exc))
        review = item.get("review")
        findings(review["approved"] if review and review["approved"] else draft, cutoff,
                 review["disposition"].capitalize() if review else "Awaiting human approval")
        if review:
            st.write(f"Review recorded: **{review['disposition']}** · {review['reviewer']}")
            if review["approved"]:
                st.json(review["approved"], expanded=False)
            record = dict(review)
        else:
            record = {"capture": captured}
        if "manual_blocker" in item:
            record["manual_blocker"] = item["manual_blocker"]
        st.download_button("Download disclosure evidence record", json.dumps(record, indent=2),
                           "apple-disclosure-review.json", "application/json", key=f"download:{review_key}")
        return review
