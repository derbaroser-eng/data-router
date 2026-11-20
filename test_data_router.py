#!/usr/bin/env python3
"""
test_data_router.py — failing tests for data-router.

Run: python workspace/products/data-router/test_data_router.py
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE / "router.py"

results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, cond, detail))


def run_router(payload: dict) -> dict:
    r = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=10,
    )
    if r.returncode != 0:
        return {"error": f"exit={r.returncode}", "stderr": r.stderr[:200]}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"error": "invalid_json", "stdout": r.stdout[:200]}


def base_payload():
    return {
        "data": {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "plan": "pro",
            "seats": 5,
            "monthly_price": 29
        },
        "rules": {
            "rename": {
                "first_name": "firstName",
                "last_name": "lastName",
                "monthly_price": "price"
            },
            "remove": ["email"],
            "compute": {
                "total": "seats * price"
            }
        }
    }


# --- test 1: rename ---
out = run_router(base_payload())
check("rename: firstName", out.get("firstName") == "John", str(out)[:100])
check("rename: lastName", out.get("lastName") == "Doe", str(out))
check("rename: price", out.get("price") == 29, str(out))

# --- test 2: remove ---
check("remove: email gone", "email" not in out, str(out))

# --- test 3: compute ---
check("compute: total", out.get("total") == 145, str(out))

# --- test 4: passthrough fields ---
check("passthrough: plan", out.get("plan") == "pro", str(out))
check("passthrough: seats", out.get("seats") == 5, str(out))

# --- test 5: rename non-existent field (skip silently) ---
p = base_payload()
p["rules"]["rename"]["nonexistent"] = "newName"
out = run_router(p)
check("rename-missing: skipped", "newName" not in out, str(out))

# --- test 6: remove non-existent field (skip silently) ---
p = base_payload()
p["rules"]["remove"].append("nonexistent")
out = run_router(p)
check("remove-missing: skipped", isinstance(out, dict), str(out)[:100])

# --- test 7: compute with addition ---
p = base_payload()
p["rules"]["compute"] = {"sum": "seats + price"}
out = run_router(p)
check("compute-add: sum", out.get("sum") == 34, str(out))

# --- test 8: compute with subtraction ---
p = base_payload()
p["rules"]["compute"] = {"diff": "price - seats"}
out = run_router(p)
check("compute-sub: diff", out.get("diff") == 24, str(out))

# --- test 9: compute with division ---
p = base_payload()
p["rules"]["compute"] = {"avg": "price / seats"}
out = run_router(p)
check("compute-div: avg", out.get("avg") == 5.8, str(out))

# --- test 10: compute with unknown field → exit 2 ---
p = base_payload()
p["rules"]["compute"] = {"bad": "unknown_field * 2"}
r = subprocess.run(
    [sys.executable, str(SCRIPT)],
    input=json.dumps(p),
    capture_output=True, text=True, timeout=10,
)
check("compute-unknown: exit 2", r.returncode == 2, f"rc={r.returncode}")

# --- test 11: invalid input (missing data) ---
r = subprocess.run(
    [sys.executable, str(SCRIPT)],
    input=json.dumps({"rules": {}}),
    capture_output=True, text=True, timeout=10,
)
check("invalid: exit 1", r.returncode == 1, f"rc={r.returncode}")

# --- test 12: invalid input (missing rules) ---
r = subprocess.run(
    [sys.executable, str(SCRIPT)],
    input=json.dumps({"data": {}}),
    capture_output=True, text=True, timeout=10,
)
check("invalid-rules: exit 1", r.returncode == 1, f"rc={r.returncode}")

# --- test 13: invalid input (non-dict data) ---
r = subprocess.run(
    [sys.executable, str(SCRIPT)],
    input=json.dumps({"data": "string", "rules": {}}),
    capture_output=True, text=True, timeout=10,
)
check("wrongtype: exit 1", r.returncode == 1, f"rc={r.returncode}")

# --- test 14: no secrets in output ---
p = base_payload()
p["data"]["secret"] = "do not leak"
p["rules"]["remove"].append("secret")
out = run_router(p)
if isinstance(out, dict):
    check("no secrets: secret not in output", "do not leak" not in json.dumps(out), str(out))

# --- test 15: deterministic ---
out1 = run_router(base_payload())
out2 = run_router(base_payload())
check("deterministic: same output", out1 == out2, f"{out1} vs {out2}")

# --- test 16: empty rules ---
p = {"data": {"a": 1, "b": 2}, "rules": {}}
out = run_router(p)
check("empty-rules: passthrough", out.get("a") == 1 and out.get("b") == 2, str(out))

# --- test 17: rename overwrites existing ---
p = base_payload()
p["data"]["firstName"] = "Jane"
p["rules"]["rename"] = {"first_name": "firstName", "monthly_price": "price"}
out = run_router(p)
check("rename-overwrite: John wins", out.get("firstName") == "John", str(out))

# --- report ---
passed = sum(1 for _, ok, _ in results if ok)
failed = [(n, d) for n, ok, d in results if not ok]
print(f"\n{passed}/{len(results)} assertions passed")
if failed:
    print("\nFAILED:")
    for n, d in failed:
        print(f"  {n}  ({d})")
    sys.exit(1)
print("ALL TESTS GREEN")
