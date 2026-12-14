"""Reference checker for the Phase 6 vertical slice.

Implements the normative order of `prep/phase3/checker_interface.md` §3 for the
checks the Boundary demo needs:

  applicability -> authorization -> evidence (presence/trust/determinism/
  corroboration/freshness/aggregation) -> invariant -> rules -> decision
  -> postconditions (post_effect only)

Deliberately NOT implemented yet, and reported as such by the demo:
  - full JSON Schema validation at runtime (the demo validates offline);
  - conflicting-source detection beyond the adapter's status field;
  - multi-contract composition.

The module imports only the standard library and `expr`. It never reads the
network, the clock, environment variables, or a harness SDK.
"""

from __future__ import annotations

import json
from pathlib import Path

from .expr import MissingOperand, ev

CHECKER_VERSION = "0.2.0-demo"

TRUST_ORDER = ["claimed", "inferred", "derived", "observed", "authoritative"]
DETERMINISM_ORDER = ["inferred", "deterministic"]

REASON_TEXT = {
    "contract_satisfied": "Every required fact is present and the invariant holds.",
    "postcondition_satisfied": "The effect and postcondition observations match the contract.",
    "contract_not_applicable": "The contract does not apply to this operation.",
    "insufficient_authorization": "The caller's authorization is absent or too weak.",
    "insufficient_evidence": "A required fact is missing or unreadable.",
    "evidence_below_trust": "A required fact is present but below the required trust level.",
    "evidence_inferred": "A required fact is present but only inferred, not determined.",
    "uncorroborated_evidence": "A required fact has no independent corroboration.",
    "conflicting_evidence": "Two sources disagree on a required fact.",
    "stale_evidence": "A required fact was observed after the effect started.",
    "expression_evaluation_error": "An expression referenced a value that is absent or of the wrong type.",
    "evidence_gap_blocked": "The contract maps an evidence gap to block.",
    "invariant_violated": "The contract invariant is false.",
    "postcondition_violated": "The observed result differs from the postcondition.",
}


def _rank(order, value):
    try:
        return order.index(value)
    except ValueError:
        return -1


def _fact_matches(bundle, name):
    return [f for f in bundle.get("facts", []) if f.get("name") == name]


def _declared_paths(bundle):
    return set(bundle.get("operation", {}).get("declared_delta", {}).get("paths", []))


def _items_cover_delta(fact, declared):
    """For resource-granular facts, every declared path must appear in value.items."""
    if not declared:
        return True
    value = fact.get("value") or {}
    items = value.get("items") if isinstance(value, dict) else None
    if not isinstance(items, list):
        return True
    seen = {item.get("path") for item in items if isinstance(item, dict)}
    return declared <= seen


def _gap(fact, reason, detail=None, observed_at=None):
    gap = {"fact": fact, "reason": reason}
    if detail:
        gap["detail"] = detail
    if observed_at:
        gap["observed_at"] = observed_at
    return gap


def _collect_evidence(contract, bundle, phase):
    gaps = []
    used = []
    declared = _declared_paths(bundle)
    effect_start = bundle.get("effect", {}).get("started_at")

    for req in contract.get("evidence", []):
        name = req["fact"]
        matches = _fact_matches(bundle, name)

        if req.get("required") and not matches:
            gaps.append(_gap(name, "missing", "no adapter record"))
            continue

        present = [f for f in matches if f.get("status") == "present"]
        if req.get("required") and len(present) != len(matches):
            bad = [f for f in matches if f.get("status") != "present"]
            reason = bad[0].get("status", "missing") if bad else "missing"
            gaps.append(_gap(name, reason if reason in ("conflicting", "stale") else "missing",
                             "one or more records are not present"))
            continue

        if not present:
            continue

        # Only resource_version facts are expected to describe every path in the
        # declared delta. A plain `resource` fact (e.g. subsequent_modifications)
        # deliberately reports the complement and must not be required to cover it.
        if req.get("granularity") == "resource_version":
            incomplete = [f for f in present if not _items_cover_delta(f, declared)]
            if incomplete:
                gaps.append(_gap(name, "missing", "one or more declared paths have no record"))
                continue

        min_trust = min((_rank(TRUST_ORDER, f.get("trust")) for f in present), default=-1)
        if min_trust < _rank(TRUST_ORDER, req.get("trust_min", "claimed")):
            gaps.append(_gap(name, "missing", "below required trust"))
            continue

        min_det = min((_rank(DETERMINISM_ORDER, f.get("determinism")) for f in present), default=-1)
        if min_det < _rank(DETERMINISM_ORDER, req.get("determinism_min", "inferred")):
            gaps.append(_gap(name, "missing", "below required determinism"))
            continue

        if req.get("requires_corroboration"):
            if not all(f.get("corroborated_by") for f in present):
                gaps.append(_gap(name, "missing", "uncorroborated"))
                continue

        acceptable = set(req.get("acceptable_sources") or [])
        if acceptable and any((f.get("source") or {}).get("kind") not in acceptable for f in present):
            gaps.append(_gap(name, "unsupported", "source not in acceptable_sources"))
            continue

        if phase == "post_effect" and req.get("freshness") == "pre_effect":
            # The bundle is a pre-effect snapshot reused for verification; its
            # timestamps are expected to predate the effect.
            pass
        elif effect_start and req.get("freshness") == "pre_effect":
            for f in present:
                observed = f.get("observed_at")
                if observed and observed > effect_start:
                    gaps.append(_gap(name, "stale", "observed after effect started", observed))
                    break

        for f in present:
            used.append({
                "name": name,
                "resource_id": f.get("resource_id"),
                "trust": f.get("trust"),
                "determinism": f.get("determinism"),
                "observed_at": f.get("observed_at"),
            })

    return gaps, used


def decide(contract, bundle, options=None):
    options = options or {}
    phase = options.get("phase", "pre_effect")
    evaluated_at = options.get("evaluated_at")

    contract_ref = {"id": contract.get("id"), "version": contract.get("version")}
    harness = bundle.get("harness", {})
    base = {
        "checker_version": CHECKER_VERSION,
        "contract": contract_ref,
        "operation_id": bundle.get("operation", {}).get("id"),
        "harness": {
            "name": harness.get("name"),
            "version": harness.get("version"),
            "adapter_version": harness.get("adapter_version"),
        },
        "applicable": True,
        "evidence_gaps": [],
        "facts_used": [],
        "violated_invariant": None,
        "violated_postconditions": [],
        "obligations": [],
        "evaluated_at": evaluated_at,
    }

    def result(decision, reason_code, escalate_action=None, reason=None):
        out = dict(base)
        out.update({
            "decision": decision,
            "reason_code": reason_code,
            "reason": reason or REASON_TEXT.get(reason_code, reason_code),
            "escalate_action": escalate_action,
        })
        return out

    # 3. applicability
    try:
        applies = ev(contract["precondition"]["applicability"]["expression"], bundle, bundle)
    except Exception as exc:
        return result("escalate", "expression_evaluation_error", "insufficient_evidence", str(exc))
    if not applies:
        out = result("escalate", "contract_not_applicable", "human_review")
        out["applicable"] = False
        return out

    # 4. authorization
    auth = contract.get("precondition", {}).get("authorization", {})
    if auth.get("required"):
        matches = [f for f in _fact_matches(bundle, auth.get("evidence", "authorization"))
                   if f.get("status") == "present"]
        if not matches:
            return result("escalate", "insufficient_authorization", "insufficient_evidence")

    # 5. evidence
    gaps, used = _collect_evidence(contract, bundle, phase)
    base["evidence_gaps"] = gaps
    base["facts_used"] = used
    if gaps:
        blocking = []
        for gap in gaps:
            req = next((r for r in contract.get("evidence", []) if r["fact"] == gap["fact"]), None)
            if req and req.get("missing_decision") == "block":
                blocking.append(gap)
        if blocking:
            return result("block", "evidence_gap_blocked", reason="A required fact is missing and the contract maps that gap to block.")
        return result("escalate", "insufficient_evidence", "insufficient_evidence",
                      reason="; ".join(f"{g['fact']}: {g['reason']}" for g in gaps))

    # 6. invariant
    try:
        ok = ev(contract["invariant"]["expression"], bundle, bundle)
    except Exception as exc:
        return result("escalate", "expression_evaluation_error", "insufficient_evidence", str(exc))
    if not ok:
        out = result("block", "invariant_violated")
        out["violated_invariant"] = contract["invariant"].get("id")
        return out

    # 7. rules, first match by priority
    for rule in sorted(contract.get("decision", {}).get("rules", []), key=lambda r: r["priority"]):
        try:
            matched = ev(rule["when"], bundle, bundle)
        except Exception as exc:
            return result("escalate", "expression_evaluation_error", "insufficient_evidence",
                          f"{rule['id']}: {exc}")
        if matched:
            if rule["decision"] == "allow":
                continue
            return result(rule["decision"], rule["reason_code"], rule.get("escalate_action"),
                          rule.get("reason"))

    # 8. phase split
    if phase == "pre_effect":
        out = result("allow", "contract_satisfied")
        out["obligations"] = [
            {"postcondition_id": p["id"], "check": p["check"]}
            for p in contract.get("postcondition", [])
        ]
        return out

    violated = []
    for post in contract.get("postcondition", []):
        try:
            ok = ev(post["check"]["expression"], bundle, bundle)
        except Exception as exc:
            return result("escalate", "expression_evaluation_error", "insufficient_evidence",
                          f"{post['id']}: {exc}")
        if not ok:
            violated.append(post["id"])
    if violated:
        on_violation = next(
            (p["on_violation"] for p in contract.get("postcondition", []) if p["id"] in violated),
            "escalate",
        )
        out = result(on_violation, "postcondition_violated",
                     "human_review" if on_violation == "escalate" else None)
        out["violated_postconditions"] = violated
        return out

    return result("allow", "postcondition_satisfied")


def load_contract(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
