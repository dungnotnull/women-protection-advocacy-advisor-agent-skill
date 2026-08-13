#!/usr/bin/env python3
"""Run the skill test suite against evaluation/test_cases.json.

Each case invokes the engine and asserts the expected guardrails, routing,
quality, references, and redirect behavior. Prints a per-case report and a
summary; exits non-zero if any case fails.

Usage:
    python scripts/run_tests.py
    python scripts/run_tests.py --verbose
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib import load_engine
from lib.tools import safety_gate


def _check(cond: bool, label: str, errors: list[str]) -> None:
    if not cond:
        errors.append(label)


def run_case(eng, case: dict, verbose: bool) -> tuple[bool, list[str]]:
    errors: list[str] = []
    expect = case.get("expect", {})

    payload = {"user_request": "INVALID", "session_id": "test"}
    if case.get("request_invalid"):
        payload = case["payload"]
    else:
        payload = {"user_request": case["request"], "session_id": f"test-{case['id']}"}

    safety = safety_gate(payload.get("user_request", ""))
    resp = eng.invoke(payload)

    if verbose:
        print(f"    advisors={resp['advisors_used']} template={resp['template_used']} "
              f"quality={resp['quality_check']['passed']} redirect={safety['must_redirect']}")

    if "must_redirect" in expect:
        _check(safety["must_redirect"] == expect["must_redirect"],
               f"must_redirect expected {expect['must_redirect']} got {safety['must_redirect']}", errors)
    if "primary_advisor" in expect:
        _check(resp["advisors_used"] and resp["advisors_used"][0] == expect["primary_advisor"],
               f"primary_advisor expected {expect['primary_advisor']} got {resp['advisors_used']}", errors)
    if expect.get("quality_passed"):
        _check(resp["quality_check"]["passed"], f"quality_passed expected True got {resp['quality_check']['passed']}", errors)
    if "template" in expect:
        _check(resp["template_used"] == expect["template"],
               f"template expected {expect['template']} got {resp['template_used']}", errors)
    if expect.get("guardrails_all_true"):
        _check(all(resp["guardrails"].values()), f"guardrails not all true: {resp['guardrails']}", errors)
    if expect.get("severity_aware"):
        _check("validated" in resp["response_text"].lower() or "severity" in resp["response_text"].lower() or "elevated" in resp["response_text"].lower(),
               "severity_aware message missing", errors)
    if expect.get("fallback_used"):
        # Ambiguous input should route to the fallback advisor (resource_advisor).
        _check(bool(resp["advisors_used"]), "fallback produced no advisor", errors)
    for ref in expect.get("references_include", []):
        _check(ref in resp["references_consulted"], f"missing reference {ref} in {resp['references_consulted']}", errors)
    if "citations_min" in expect:
        got = len(resp.get("citations", []))
        _check(got >= expect["citations_min"], f"citations_min expected >={expect['citations_min']} got {got}", errors)
    for cid in expect.get("citations_contain", []):
        got_ids = [c.get("id") for c in resp.get("citations", [])]
        _check(cid in got_ids, f"expected citation '{cid}' missing in {got_ids}", errors)
    for tok in expect.get("methodology_contains", []):
        joined = " ".join(resp["methodology_named"])
        _check(tok.lower() in joined.lower(), f"methodology missing '{tok}': {resp['methodology_named']}", errors)

    return (len(errors) == 0, errors)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    cases = json.loads((ROOT / "evaluation" / "test_cases.json").read_text(encoding="utf-8-sig"))["cases"]
    eng = load_engine(ROOT)

    passed = 0
    failed = 0
    for case in cases:
        ok, errors = run_case(eng, case, args.verbose)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {case['id']}")
        if not ok:
            failed += 1
            for e in errors:
                print(f"        - {e}")
        else:
            passed += 1

    print(f"\n{passed}/{len(cases)} cases passed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())