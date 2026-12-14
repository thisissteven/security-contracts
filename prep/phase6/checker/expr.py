"""JSON Logic subset evaluator for the Phase 6 demo checker.

Like `prep/phase3/validate_schemas.py:ev`, but with one deliberate change:
an operator that receives an absent operand raises `MissingOperand` instead of
silently comparing `None`.  That is the expression-level form of "missing
evidence is not safety".
"""

from __future__ import annotations


class MissingOperand(ValueError):
    pass


ROOT_PREFIXES = ("facts", "operation", "resources", "effect", "postconditions")


def resolve(var, data, root):
    if isinstance(var, list):
        var = ".".join(str(x) for x in var)
    if var == "":
        return data
    parts = str(var).split(".")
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


def _require(value, op):
    if value is None:
        raise MissingOperand(f"{op}: operand is absent")
    return value


def ev(expr, data, root):
    if not isinstance(expr, dict) or len(expr) != 1:
        return expr
    op, args = next(iter(expr.items()))

    if op == "var":
        # A var may resolve to None; the caller decides whether that is fatal.
        return resolve(args, data, root)

    if op == "if":
        cond, yes, no = args
        return ev(yes, data, root) if _require(ev(cond, data, root), "if") else ev(no, data, root)

    # Quantifiers take a collection and a *predicate*. The predicate must be
    # evaluated once per item, never eagerly against the root, so handle these
    # before the generic argument evaluation below.
    if op in ("all", "some", "count_where"):
        if not isinstance(args, list) or len(args) != 2:
            raise ValueError(f"{op} requires [collection, predicate]")
        arr, pred = args
        items = _require(ev(arr, data, root), op)
        if not isinstance(items, list):
            raise ValueError(f"{op} requires an array")
        results = [ev(pred, item, root) for item in items]
        if op == "all":
            return all(results)
        if op == "some":
            return any(results)
        return sum(1 for r in results if r)

    if not isinstance(args, list):
        args = [args]
    vals = [ev(a, data, root) for a in args]

    if op == "and":
        return all(_require(v, "and") for v in vals)
    if op == "or":
        return any(_require(v, "or") for v in vals)
    if op == "not":
        return not _require(vals[0], "not")
    if op == "==":
        return _require(vals[0], "==") == _require(vals[1], "==")
    if op == "!=":
        return _require(vals[0], "!=") != _require(vals[1], "!=")
    if op == ">":
        return _require(vals[0], ">") > _require(vals[1], ">")
    if op == ">=":
        return _require(vals[0], ">=") >= _require(vals[1], ">=")
    if op == "<":
        return _require(vals[0], "<") < _require(vals[1], "<")
    if op == "<=":
        return _require(vals[0], "<=") <= _require(vals[1], "<=")
    if op == "in":
        return _require(vals[0], "in") in _require(vals[1], "in")
    if op == "subset":
        left = _require(vals[0], "subset")
        right = _require(vals[1], "subset")
        if not isinstance(left, list) or not isinstance(right, list):
            raise ValueError("subset requires two arrays")
        return set(left) <= set(right)
    if op == "disjoint":
        left = _require(vals[0], "disjoint")
        right = _require(vals[1], "disjoint")
        if not isinstance(left, list) or not isinstance(right, list):
            raise ValueError("disjoint requires two arrays")
        return not (set(left) & set(right))
    raise ValueError(f"unsupported operator {op}")
