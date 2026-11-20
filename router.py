#!/usr/bin/env python3
"""
router.py — deterministic data router.

Reads JSON from stdin, writes JSON to stdout.
No external calls, no file I/O, no secrets in output.
"""
import json
import re
import sys


def apply_rename(data, rename_map):
    result = dict(data)
    for src, dst in rename_map.items():
        if src in result:
            result[dst] = result.pop(src)
    return result


def apply_remove(data, remove_list):
    result = dict(data)
    for field in remove_list:
        result.pop(field, None)
    return result


def safe_eval(expr, context):
    """Safely evaluate a simple arithmetic expression."""
    # Only allow field names, numbers, and basic operators
    if not re.match(r'^[\w\s+\-*/().]+$', expr):
        raise ValueError(f"Invalid expression: {expr}")
    # Replace field names with their values
    tokens = re.findall(r'[a-zA-Z_]\w*|\d+\.?\d*|[+\-*/()]', expr)
    eval_expr = ""
    for token in tokens:
        if token in context:
            eval_expr += str(context[token])
        elif token in '+-*/()':
            eval_expr += token
        else:
            try:
                float(token)
                eval_expr += token
            except ValueError:
                raise ValueError(f"Unknown field: {token}")
    return eval(eval_expr)


def apply_compute(data, compute_map):
    result = dict(data)
    for target, expr in compute_map.items():
        try:
            result[target] = safe_eval(expr, result)
        except Exception as e:
            print(f"error: compute '{target}': {e}", file=sys.stderr)
            return None
    return result


def route(data, rules):
    result = dict(data)
    rename = rules.get("rename", {})
    remove = rules.get("remove", [])
    compute = rules.get("compute", {})
    result = apply_rename(result, rename)
    result = apply_remove(result, remove)
    if compute:
        result = apply_compute(result, compute)
        if result is None:
            return None
    return result


def main():
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("error: invalid JSON", file=sys.stderr)
        return 1

    if not isinstance(payload, dict):
        print("error: input must be a JSON object", file=sys.stderr)
        return 1

    if "data" not in payload:
        print("error: missing 'data' field", file=sys.stderr)
        return 1

    if "rules" not in payload:
        print("error: missing 'rules' field", file=sys.stderr)
        return 1

    if not isinstance(payload["data"], dict):
        print("error: 'data' must be an object", file=sys.stderr)
        return 1

    if not isinstance(payload["rules"], dict):
        print("error: 'rules' must be an object", file=sys.stderr)
        return 1

    result = route(payload["data"], payload["rules"])
    if result is None:
        return 2

    json.dump(result, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
