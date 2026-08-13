#!/usr/bin/env python3
"""Validate the full skill package: config schema, registry schemas, cross-references,
reference files, output templates, and tool/hook handler resolution.

Exit code 0 = all checks pass; non-zero = one or more failures (printed).

Usage:
    python scripts/validate_skill.py
    python scripts/validate_skill.py --strict   # treat warnings as failures
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.config import ConfigError, load_config
from lib.registry import RegistryError, load_registry
from lib.tools import available_tools, resolve_handler
from lib.validators import SchemaName, validate_instance


def _ok(msg: str) -> None:
    print(f"  [PASS] {msg}")


def _fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def _warn(msg: str) -> None:
    print(f"  [WARN] {msg}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate the skill package.")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = ap.parse_args()

    failures: list[str] = []
    warnings: list[str] = []

    print("== Config ==")
    try:
        cfg = load_config(ROOT, validate=True)
        _ok(f"config.yaml + feature_flags.yaml valid against settings.schema.json (skill={cfg.get('skill.name')} v{cfg.get('skill.version')})")
    except ConfigError as exc:
        _fail(str(exc))
        failures.append(f"config: {exc}")
        cfg = None

    print("== Registry ==")
    reg = None
    if cfg is not None:
        try:
            reg = load_registry(cfg)
            _ok(f"skill_registry.json + sub_advisors/tools/hooks valid; {len(reg.sub_advisors)} advisors, "
                f"{len(reg.tools)} tools, {len(reg.hooks)} hooks, {len(reg.references)} references")
        except RegistryError as exc:
            _fail(str(exc))
            failures.append(f"registry: {exc}")

    print("== Knowledge base ==")
    if reg is not None:
        kb_path = ROOT / "assets" / "registry" / "knowledge_base.json"
        if not kb_path.exists():
            _fail("missing assets/registry/knowledge_base.json")
            failures.append("missing knowledge_base.json")
        else:
            try:
                import jsonschema as _js
                kb = json.loads(kb_path.read_text(encoding="utf-8-sig"))
                kbs = json.loads((ROOT / "assets" / "schemas" / "knowledge_base.schema.json").read_text(encoding="utf-8-sig"))
                _js.validate(instance=kb, schema=kbs)
                ids = [pp.get("id") for pp in kb.get("papers", [])]
                unique = len(ids) == len(set(ids))
                _ok(f"knowledge_base.json valid ({len(ids)} papers, unique ids={unique})")
                if not unique:
                    _fail("knowledge_base paper ids are not unique")
                    failures.append("knowledge_base duplicate ids")
                for pp in kb.get("papers", []):
                    for ref in pp.get("applied_in", {}).get("references", []):
                        if not (ROOT / ref).exists():
                            _fail(f"knowledge_base paper {pp.get('id')} -> missing {ref}")
                            failures.append(f"kb missing ref {ref}")
                    for aid in pp.get("applied_in", {}).get("advisors", []):
                        if aid not in reg.sub_advisors:
                            _fail(f"knowledge_base paper {pp.get('id')} -> unknown advisor {aid}")
                            failures.append(f"kb unknown advisor {aid}")
            except Exception as exc:
                _fail(f"knowledge_base validation error: {exc}")
                failures.append(f"knowledge_base: {exc}")

    print("== Reference files ==")
    if reg is not None:
        for ref in reg.references:
            p = ROOT / ref["path"]
            if not p.exists():
                _fail(f"missing reference: {ref['path']}")
                failures.append(f"missing reference: {ref['path']}")
            elif p.stat().st_size < 200:
                _warn(f"reference unusually short: {ref['path']} ({p.stat().st_size} bytes)")
                warnings.append(f"short reference: {ref['path']}")
            else:
                _ok(f"{ref['path']} ({p.stat().st_size} bytes)")

    print("== Output templates ==")
    if reg is not None:
        for tid, tmpl in reg.output_templates.items():
            p = ROOT / "assets" / "templates" / f"{tid}_template.md"
            if not p.exists() and tid != "redirect":
                _warn(f"no template file for '{tid}' (expected {p.name})")
                warnings.append(f"missing template file: {tid}")
            else:
                _ok(f"template '{tid}' registered (structure: {len(tmpl.get('structure', []))} sections)")

    print("== Tool & hook handler resolution ==")
    if reg is not None:
        for tname, t in reg.tools.items():
            try:
                resolve_handler(t.handler)
                _ok(f"tool '{tname}' -> {t.handler}")
            except KeyError as exc:
                _fail(f"tool '{tname}' handler unresolved: {exc}")
                failures.append(f"unresolved tool handler: {tname}")
        for hname, h in reg.hooks.items():
            # Hooks are imported by name from lib.hooks; verify the attribute exists.
            from lib import hooks as hooks_mod
            if not hasattr(hooks_mod, h.name):
                _fail(f"hook '{hname}' handler not found in lib.hooks")
                failures.append(f"unresolved hook handler: {hname}")
            else:
                _ok(f"hook '{hname}' -> lib.hooks.{h.name}")

    print("== Engine smoke test ==")
    if reg is not None and cfg is not None:
        try:
            from lib import load_engine
            eng = load_engine(ROOT)
            resp = eng.invoke({"user_request": "What are risk factors for IPV?", "session_id": "validate"})
            if not resp["quality_check"]["passed"]:
                _fail("smoke-test response failed quality checklist")
                failures.append("smoke-test quality failed")
            else:
                _ok("smoke-test invoke produced a guardrail-compliant response")
        except Exception as exc:  # noqa: BLE001
            _fail(f"smoke-test raised: {exc}")
            failures.append(f"smoke-test: {exc}")

    print()
    total = len(failures) + (len(warnings) if args.strict else 0)
    if total == 0:
        print(f"VALIDATION PASSED ({len(warnings)} warnings).")
        return 0
    print(f"VALIDATION FAILED: {len(failures)} failure(s), {len(warnings)} warning(s).")
    for f in failures:
        print(f"  - {f}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())