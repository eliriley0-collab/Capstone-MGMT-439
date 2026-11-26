"""Purdue transport, strict disclosure interpretation validation and human review gate."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ai_evidence import evidence_at

ENDPOINT = "https://genai.rcac.purdue.edu/api/chat/completions"
REQUIRED = ("base", "downside")
OPTIONAL = ("higher_ai_cost",)
MAX_BYTES = 24_000
ORIGINS = {"live", "manual"}
APPROVALS = {"accept", "approve with qualifications", "correct"}


def object_schema(properties):
    return {"type": "object", "additionalProperties": False,
            "required": list(properties), "properties": properties}


def response_schema(evidence):
    text = {"type": "string", "minLength": 12, "maxLength": 500}
    risks = object_schema({
        "source_id": {"type": "string", "enum": list(evidence)},
        "evidence_quote": {"type": "string", "enum": sorted({row["quote"] for row in evidence.values()})},
        "risk_id": {"type": "string", "enum": sorted({row["risk"] for row in evidence.values()})},
        "affected_drivers": {"type": "array", "minItems": 1, "maxItems": 2, "uniqueItems": True,
                             "items": {"type": "string", "enum": sorted({
                                 driver for row in evidence.values() for driver in row["drivers"]})}},
        "scenario_id": {"type": "string", "enum": ["downside", *OPTIONAL]},
        "mechanism": text,
        "uncertainty": text,
    })
    return object_schema({"risks": {"type": "array", "minItems": 1, "maxItems": len(evidence),
                                    "items": risks}})


def exact_prompt(cutoff):
    evidence = evidence_at(cutoff)
    if not evidence:
        raise ValueError("No reviewed disclosures are available for this cutoff.")
    return (
        "Interpret material Apple operating risks for an educational investment committee. "
        "Select and prioritize the evidence you consider material. Explain in conditional language how "
        "each risk may affect its driver and what remains uncertain. Use only supplied evidence. "
        "Return only a JSON object conforming to the schema. Keep each exact evidence quote paired with "
        "its source and use at most one row per risk. Do not supply financial values, forecasts, "
        "targets, or trading actions. Component pressure maps to the existing downside. AI spending may "
        "require the existing higher_ai_cost case: it stresses R&D and capex together, but the evidence "
        "here only supports an R&D linkage. Treat any capex shock as a modeled proxy, not a disclosed outcome. "
        "Base and downside are mandatory regardless of your output.\n"
        f"Disclosure cutoff: {cutoff.isoformat()}\n"
        f"Evidence: {json.dumps(evidence, sort_keys=True)}\n"
        f"Output schema: {json.dumps(response_schema(evidence), sort_keys=True)}"
    )


def load_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON field.")
            result[key] = value
        return result

    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Response is missing or too large.")
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Expected a single JSON object.") from exc


def validate_response(raw, cutoff):
    evidence = evidence_at(cutoff)
    schema = response_schema(evidence)
    result = load_json(raw)
    if type(result) is not dict or set(result) != {"risks"} or type(result["risks"]) is not list:
        raise ValueError("Expected exactly one risks array.")
    risks = result["risks"]
    if not 1 <= len(risks) <= len(evidence):
        raise ValueError("Invalid risk count for the evidence cutoff.")
    seen = set()
    required_fields = schema["properties"]["risks"]["items"]["required"]
    for risk in risks:
        if type(risk) is not dict or set(risk) != set(required_fields):
            raise ValueError("Unexpected or missing risk fields.")
        if any(type(risk[key]) is not str for key in required_fields if key != "affected_drivers"):
            raise ValueError("Risk fields must be strings except affected_drivers.")
        source = evidence.get(risk["source_id"])
        if source is None or risk["evidence_quote"] != source["quote"]:
            raise ValueError("Unknown, unavailable, or unsupported evidence citation.")
        if risk["risk_id"] != source["risk"] or risk["scenario_id"] != source["scenario"]:
            raise ValueError("Risk or scenario is not permitted for the cited disclosure.")
        drivers = risk["affected_drivers"]
        if (type(drivers) is not list or not 1 <= len(drivers) <= 2
                or any(type(driver) is not str or driver not in source["drivers"] for driver in drivers)
                or len(set(drivers)) != len(drivers)):
            raise ValueError("Affected drivers are unsupported by the cited disclosure.")
        if risk["risk_id"] in seen:
            raise ValueError("Duplicate governed risk.")
        seen.add(risk["risk_id"])
        for field in ("mechanism", "uncertainty"):
            value = risk[field].strip()
            if not 12 <= len(value) <= 500 or re.search(r"[\d%$€£]", value):
                raise ValueError("Narrative must be qualitative, bounded and free of numerical claims.")
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def call_purdue(cutoff):
    key = os.environ.get("GENAI_API_KEY", "").strip()
    model = os.environ.get("GENAI_MODEL", "gpt-oss:120b").strip()
    backend = os.environ.get("GENAI_BACKEND", "vllm").strip()
    if not key:
        raise ValueError("GENAI_API_KEY is missing. Use the manual workflow if API access is unavailable.")
    if not model or backend not in {"vllm", "ollama"}:
        raise ValueError("Set GENAI_MODEL and GENAI_BACKEND (vllm or ollama).")
    prompt = exact_prompt(cutoff)
    schema = response_schema(evidence_at(cutoff))
    body = {"model": model, "stream": False, "max_tokens": 2500,
            "messages": [{"role": "user", "content": prompt}]}
    if backend == "vllm":
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "apple_risks", "schema": schema}}
    else:
        body["format"] = schema
    request = Request(ENDPOINT, json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    }, method="POST")
    try:
        with build_opener(NoRedirect()).open(request, timeout=45) as response:
            payload = json.loads(response.read(150_001))
        choice = payload["choices"][0]
        raw = choice["message"]["content"]
        if choice.get("finish_reason") != "stop" or not isinstance(raw, str) or len(raw.encode()) > MAX_BYTES:
            raise ValueError("Incomplete response")
    except HTTPError as exc:
        raise ValueError(f"Purdue API returned HTTP {exc.code}. Manual fallback is available.") from None
    except (URLError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("Purdue API did not return a usable completed response. Manual fallback is available.") from None
    return capture(raw, "live", payload.get("model") or model, datetime.now(timezone.utc).date(), cutoff)


def capture(raw, origin, model, run_date, cutoff):
    if (origin not in ORIGINS or not isinstance(model, str) or not model.strip()
            or len(model) > 120 or not isinstance(raw, str) or not raw.strip()
            or len(raw.encode()) > MAX_BYTES or not cutoff <= run_date <= datetime.now(timezone.utc).date()):
        raise ValueError("Original response, model label and valid execution date are required.")
    return {"origin": origin, "model": model.strip(), "run_date": run_date.isoformat(),
            "cutoff": cutoff.isoformat(), "prompt": exact_prompt(cutoff), "raw": raw}


def import_capture(raw, cutoff):
    if len(raw.encode()) > MAX_BYTES * 3:
        raise ValueError("Saved response record is too large.")
    try:
        record = json.loads(raw)
        captured = record["capture"]
        restored = capture(captured["raw"], captured["origin"], captured["model"],
                           date.fromisoformat(captured["run_date"]), cutoff)
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Saved record is missing valid capture metadata.") from exc
    if captured != restored:
        raise ValueError("Saved response belongs to a different prompt or cutoff.")
    return restored


def human_review(captured, candidate, cutoff, disposition, reviewer, rationale, confirmed):
    if captured["prompt"] != exact_prompt(cutoff):
        raise ValueError("Review must use the exact active evidence prompt.")
    if not confirmed or not reviewer.strip() or not rationale.strip():
        raise ValueError("Reviewer, rationale and source-level attestation are required.")
    if disposition not in APPROVALS | {"reject"}:
        raise ValueError("Unknown review disposition.")
    if disposition in {"accept", "approve with qualifications"} and candidate != captured["raw"]:
        raise ValueError("Record edits as a correction.")
    if disposition == "correct" and candidate == captured["raw"]:
        raise ValueError("A correction requires revised JSON.")
    validated = None if disposition == "reject" else validate_response(candidate, cutoff)
    return {"capture": captured, "disposition": disposition, "reviewer": reviewer.strip(),
            "rationale": rationale.strip(), "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "approved": validated}


def scenario_selection(review):
    optional = set()
    if review and review["disposition"] in APPROVALS:
        optional = {row["scenario_id"] for row in review["approved"]["risks"]}
    return (*REQUIRED, *(name for name in OPTIONAL if name in optional))


def capture_id(captured):
    return sha256(json.dumps(captured, sort_keys=True).encode()).hexdigest()
