# evaluation/ — Test Cases & QA

Deterministic test suite for the skill engine. Cases are JSON so non-developers
can review expected behavior for safety-sensitive redirects.

- `test_cases.json` — 11 cases covering: each sub-advisor routing + grounding,
  specific-situation redirect, individual-assessment redirect, behavioral-script
  redirect, ambiguous fallback, and schema-invalid input handling.
- Run via `python scripts/run_tests.py` (used by `run_tests.py`).

## What each case asserts

- `must_redirect` matches the safety gate.
- `primary_advisor` matches the router's top selection.
- `quality_passed` is true (disclaimer + methodology + pattern-level + redirect + not-professional-advice).
- `template` matches the registered output template.
- `guardrails_all_true` for redirect cases.
- `severity_aware` message present when severity indicators appear.
- `references_include` / `methodology_contains` for grounding correctness.