# SPEC — Data Router

## What it does

Takes a JSON object and a set of transformation rules, and outputs a new JSON object
with fields renamed, restructured, or computed. Deterministic rules only.

## What it does NOT do

- Does not connect to any external API
- Does not use an LLM
- Does not store data
- Does not validate against a schema

## Input

```json
{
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
```

## Output

```json
{
  "firstName": "John",
  "lastName": "Doe",
  "plan": "pro",
  "seats": 5,
  "price": 29,
  "total": 145
}
```

## Exit codes

- `0` — success
- `1` — invalid input (missing `data` or `rules`, wrong types)
- `2` — rule evaluation error (unknown field, invalid expression)

## Rules (deterministic, no ML)

### rename
- Map of `source_field: target_field`
- If source field does not exist in data, skip silently
- If target field already exists, overwrite

### remove
- List of field names to remove from output
- If field does not exist, skip silently

### compute
- Map of `target_field: expression`
- Expression is a simple arithmetic expression using field names
- Supported operators: `+`, `-`, `*`, `/`
- Field names in expression must exist in data (after rename)
- If expression cannot be evaluated, exit code 2

## Constraints

- No external API calls
- No file I/O beyond reading stdin and writing stdout
- No secrets in output
- Deterministic: same input → same output
