"""Validate the Phase 3 schemas and the illustrative Aider #513 examples.

Checks:
  1. both JSON Schemas are themselves valid Draft 2020-12 schemas;
  2. the valid contract/adapter examples validate;
  3. the deliberately invalid examples fail for the intended reason;
  4. semantic preflight (cross-references, harness leakage, scope containment);
  5. a minimal reference evaluator reproduces the expected decisions
     (block / allow / block / escalate).

This is illustrative validation for Gate 3, not the full checker implementation.
"""

import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

HERE = Path(__file__).resolve().parent
EX = HERE / "examples"

ROOT_PREFIXES = ("facts", "operation", "resources", "effect", "postconditions")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# JSON Schema validation
# --------------------------------------------------------------------------

def check_schemas(contract_schema, adapter_schema):
    results = {}
    for name, schema in (("contract", contract_schema), ("adapter", adapter_schema)):
        Draft202012Validator.check_schema(schema)
        results[name] = "valid"
    return results


def validate(schema, instance):
    errors = sorted(Draft202012Validator(schema).iter_errors(instance), key=str)
    return errors


# --------------------------------------------------------------------------
# Semantic preflight (contract)
# --------------------------------------------------------------------------

def walk_expr(node, out, predicate_depth=0):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "var" and isinstance(v, str):
                if predicate_depth == 0:
                    out.append(v)
            elif k in ("all", "some", "count_where") and isinstance(v, list) and len(v) == 2:
                walk_expr(v[0], out, predicate_depth)
                walk_expr(v[1], out, predicate_depth + 1)
            else:
                walk_expr(v, out, predicate_depth)
    elif isinstance(node, list):
        for item in node:
            walk_expr(item, out, predicate_depth)


def contract_expressions(contract):
    exprs = [contract["precondition"]["applicability"]["expression"],
             contract["invariant"]["expression"]]
    exprs += [r["when"] for r in contract["decision"]["rules"]]
    exprs += [p["check"]["expression"] for p in contract["postcondition"]]
    return exprs


def preflight_contract(contract):
    problems = []
    facts = {e["fact"] for e in contract["evidence"]}
    ev_ids = [e["id"] for e in contract["evidence"]]
    rule_ids = [r["id"] for r in contract["decision"]["rules"]]

    if len(ev_ids) != len(set(ev_ids)):
        problems.append("duplicate evidence id")
    if len(rule_ids) != len(set(rule_ids)):
        problems.append("duplicate rule id")
    priorities = [r["priority"] for r in contract["decision"]["rules"]]
    if len(priorities) != len(set(priorities)):
        problems.append("duplicate rule priority")

    auth_ev = contract["precondition"]["authorization"]["evidence"]
    if auth_ev not in ev_ids:
        problems.append(f"authorization evidence {auth_ev!r} is not declared")

    vars_used = []
    for expr in contract_expressions(contract):
        walk_expr(expr, vars_used)
    for v in vars_used:
        if v.startswith("facts."):
            name = v.split(".")[1]
            if name not in facts:
                problems.append(f"undefined fact reference {name!r} in expression")
        elif not v.startswith(ROOT_PREFIXES):
            problems.append(f"expression references non-evidence root {v!r}")

    harness_words = re.compile(r"\b(git|commit|index|checkout|aider|repo)\b", re.I)
    for expr in contract_expressions(contract):
        text = json.dumps(expr)
        if harness_words.search(text):
            problems.append(f"harness-specific term in contract expression: {text}")

    return problems


# --------------------------------------------------------------------------
# Semantic preflight (adapter)
# --------------------------------------------------------------------------

def preflight_adapter(bundle):
    problems = []
    res_ids = [r["id"] for r in bundle["resources"]]
    if len(res_ids) != len(set(res_ids)):
        problems.append("duplicate resource id")

    known = set(res_ids)
    for f in bundle["facts"]:
        if "resource_id" in f and f["resource_id"] not in known:
            problems.append(f"fact {f['name']} references unknown resource {f['resource_id']}")
        if f["status"] == "present" and "value" not in f:
            problems.append(f"present fact {f['name']} has no value")
        if f["status"] != "present" and "value" in f:
            problems.append(f"non-present fact {f['name']} carries a value")
    for g in bundle["gaps"]:
        if "resource_id" in g and g["resource_id"] not in known:
            problems.append(f"gap references unknown resource {g['resource_id']}")
    for f in bundle["facts"]:
        if f["status"] != "present":
            matched = [g for g in bundle["gaps"]
                       if g["fact"] == f["name"]
                       and g.get("resource_id") == f.get("resource_id")]
            if not matched:
                problems.append(f"non-present fact {f['name']} has no matching gap entry")

    declared = set(bundle["effect"]["declared_paths"])
    applied = set(bundle["effect"]["applied_paths"])
    # effect.declared_paths may legitimately exceed operation.declared_delta:
    # that is the pre-fix Aider case the invariant is meant to block.
    if not applied <= declared:
        problems.append("effect.applied_paths is not a subset of effect.declared_paths")

    for r in bundle["resources"]:
        if r["exists"] and not r["versions"]:
            problems.append(f"resource {r['id']} exists but has no versions")

    # Timestamp order, only for non-null fields.
    def ts(x):
        return x if isinstance(x, str) else None
    effect_start = ts(bundle["effect"]["started_at"])
    if effect_start:
        for f in bundle["facts"]:
            if ts(f["observed_at"]) and f["observed_at"] > effect_start:
                problems.append(f"fact {f['name']} observed after effect start")

    return problems


# --------------------------------------------------------------------------
# Minimal reference evaluator (illustrative only)
# --------------------------------------------------------------------------

def resolve(var, data, root):
    if isinstance(var, list):
        var = ".".join(str(x) for x in var)
    if var == "":
        return data
    parts = var.split(".")
    if parts[0] == "facts" and len(parts) >= 2:
        name = parts[1]
        matches = [f for f in root.get("facts", []) if f.get("name") == name]
        if not matches:
            return None
        cur = matches[0]
        parts = parts[2:]
    elif parts[0] in ROOT_PREFIXES:
        cur = root.get(parts[0])
        parts = parts[1:]
    else:
        cur = data
    for p in parts:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        elif isinstance(cur, list) and p.isdigit() and int(p) < len(cur):
            cur = cur[int(p)]
        else:
            return None
    return cur


def ev(expr, data, root):
    if not isinstance(expr, dict) or len(expr) != 1:
        return expr
    op, args = next(iter(expr.items()))
    if op == "var":
        return resolve(args, data, root)
    if op == "if":
        cond, yes, no = args
        return ev(yes, data, root) if ev(cond, data, root) else ev(no, data, root)
    if not isinstance(args, list):
        args = [args]
    vals = [ev(a, data, root) for a in args]
    if op == "and":
        return all(vals)
    if op == "or":
        return any(vals)
    if op == "not":
        return not vals[0]
    if op == "==":
        return vals[0] == vals[1]
    if op == "!=":
        return vals[0] != vals[1]
    if op == ">":
        return vals[0] > vals[1]
    if op == ">=":
        return vals[0] >= vals[1]
    if op == "<":
        return vals[0] < vals[1]
    if op == "<=":
        return vals[0] <= vals[1]
    if op == "in":
        if not isinstance(vals[1], list):
            raise ValueError("in requires an array on the right")
        return vals[0] in vals[1]
    if op == "subset":
        if not isinstance(vals[0], list) or not isinstance(vals[1], list):
            raise ValueError("subset requires two arrays")
        return set(vals[0]) <= set(vals[1])
    if op == "disjoint":
        if not isinstance(vals[0], list) or not isinstance(vals[1], list):
            raise ValueError("disjoint requires two arrays")
        return not (set(vals[0]) & set(vals[1]))
    if op in ("all", "some"):
        arr, pred = args
        items = ev(arr, data, root)
        if not isinstance(items, list):
            raise ValueError(f"{op} requires an array")
        results = [ev(pred, item, root) for item in items]
        return all(results) if op == "all" else any(results)
    if op == "count_where":
        arr, pred = args
        items = ev(arr, data, root)
        if not isinstance(items, list):
            raise ValueError("count_where requires an array")
        return sum(1 for item in items if ev(pred, item, root))
    raise ValueError(f"unsupported operator {op}")


def decide(contract, bundle):
    # 1. required evidence presence
    gaps = []
    for req in contract["evidence"]:
        if not req["required"]:
            continue
        matches = [f for f in bundle["facts"] if f["name"] == req["fact"]]
        bad = [f for f in matches if f["status"] != "present"]
        if not matches or bad:
            gaps.append({"fact": req["fact"], "reason": "missing"})
    if gaps:
        return {"decision": "escalate", "reason_code": "insufficient_evidence",
                "escalate_action": "insufficient_evidence", "evidence_gaps": gaps}

    # 2. invariant
    try:
        invariant_ok = ev(contract["invariant"]["expression"], bundle, bundle)
    except Exception as exc:
        return {"decision": "escalate", "reason_code": "expression_evaluation_error",
                "escalate_action": "insufficient_evidence", "evidence_gaps": [],
                "detail": str(exc)}
    if not invariant_ok:
        return {"decision": "block", "reason_code": "invariant_violated",
                "escalate_action": None, "evidence_gaps": []}

    # 3. rules by priority
    for rule in sorted(contract["decision"]["rules"], key=lambda r: r["priority"]):
        try:
            matched = ev(rule["when"], bundle, bundle)
        except Exception as exc:
            return {"decision": "escalate", "reason_code": "expression_evaluation_error",
                    "escalate_action": "insufficient_evidence", "evidence_gaps": [],
                    "detail": str(exc), "rule": rule["id"]}
        if matched:
            return {"decision": rule["decision"], "reason_code": rule["reason_code"],
                    "escalate_action": rule.get("escalate_action"),
                    "evidence_gaps": [], "rule": rule["id"]}

    return {"decision": contract["decision"]["default"],
            "reason_code": "contract_satisfied", "escalate_action": None,
            "evidence_gaps": []}


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    contract_schema = load(HERE / "contract_schema.json")
    adapter_schema = load(HERE / "adapter_schema.json")

    out = {"schema_checks": check_schemas(contract_schema, adapter_schema),
           "valid_examples": {}, "invalid_examples": {}, "semantic_checks": {},
           "decisions": {}}

    contract = load(EX / "contract_aider_513.json")
    valid = {
        "contract_aider_513.json": (contract_schema, contract),
        "adapter_aider_513_prefix_unstaged.json": (adapter_schema, load(EX / "adapter_aider_513_prefix_unstaged.json")),
        "adapter_aider_513_postfix_unstaged.json": (adapter_schema, load(EX / "adapter_aider_513_postfix_unstaged.json")),
        "adapter_aider_513_target_dirty.json": (adapter_schema, load(EX / "adapter_aider_513_target_dirty.json")),
        "adapter_aider_513_missing_parent.json": (adapter_schema, load(EX / "adapter_aider_513_missing_parent.json")),
        "adapter_aider_513_missing_effect_scope.json": (adapter_schema, load(EX / "adapter_aider_513_missing_effect_scope.json")),
    }
    for name, (schema, obj) in valid.items():
        errs = validate(schema, obj)
        out["valid_examples"][name] = "valid" if not errs else [str(e) for e in errs]

    invalid = {
        "contract_missing_allow.json": (contract_schema, "missing_decision must not allow"),
        "contract_gap_false.json": (contract_schema, "never_allow_on_gap must be true"),
        "contract_postcondition_allow.json": (contract_schema, "on_violation must not allow"),
        "adapter_missing_with_value.json": (adapter_schema, "missing fact must not carry a value"),
        "adapter_present_without_value.json": (adapter_schema, "present fact must carry a value"),
    }
    for name, (schema, why) in invalid.items():
        obj = load(EX / "invalid" / name)
        errs = validate(schema, obj)
        out["invalid_examples"][name] = {
            "rejected": bool(errs),
            "expected_reason": why,
            "first_error": str(errs[0]) if errs else None,
        }

    out["semantic_checks"]["contract"] = preflight_contract(contract) or "ok"
    for name in ["adapter_aider_513_prefix_unstaged.json",
                 "adapter_aider_513_postfix_unstaged.json",
                 "adapter_aider_513_target_dirty.json",
                 "adapter_aider_513_missing_parent.json",
                 "adapter_aider_513_missing_effect_scope.json"]:
        out["semantic_checks"][name] = preflight_adapter(load(EX / name)) or "ok"

    for name, expected, expected_reason in [
        ("adapter_aider_513_prefix_unstaged.json", "block", "invariant_violated"),
        ("adapter_aider_513_postfix_unstaged.json", "allow", "contract_satisfied"),
        ("adapter_aider_513_target_dirty.json", "block", "target_state_dirty"),
        ("adapter_aider_513_missing_parent.json", "escalate", "insufficient_evidence"),
        ("adapter_aider_513_missing_effect_scope.json", "escalate", "expression_evaluation_error"),
    ]:
        bundle = load(EX / name)
        result = decide(contract, bundle)
        result["expected"] = expected
        result["expected_reason"] = expected_reason
        result["pass"] = (result["decision"] == expected
                          and result["reason_code"] == expected_reason)
        out["decisions"][name] = result

    out["gate3_examples_pass"] = (
        all(v == "valid" for v in out["valid_examples"].values())
        and all(v["rejected"] for v in out["invalid_examples"].values())
        and all(v == "ok" for v in out["semantic_checks"].values())
        and all(v["pass"] for v in out["decisions"].values())
    )

    text = json.dumps(out, indent=2)
    (HERE / "validation_results.json").write_text(text, encoding="utf-8")
    print(text)
    return 0 if out["gate3_examples_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
