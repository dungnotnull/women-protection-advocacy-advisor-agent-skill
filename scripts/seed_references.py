#!/usr/bin/env python3
"""Seed / self-heal the references index in the skill registry.

Scans ``references/*.md``, reconciles them against
``assets/registry/skill_registry.json`` -> ``references``, and reports (and
optionally writes) missing or orphaned entries. It also verifies every
sub-advisor's ``primary_reference`` and ``secondary_references`` point to
files that exist.

Usage:
    python scripts/seed_references.py            # report only (dry-run)
    python scripts/seed_references.py --write    # apply fixes in place
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "assets" / "registry" / "skill_registry.json"
REFS_DIR = ROOT / "references"
sys.path.insert(0, str(ROOT / "scripts"))

from lib.config import load_config
from lib.registry import load_registry


def _advisor_for_ref(path: str, reg) -> str:
    for r in reg.references:
        if r["path"] == path:
            return r["advisor"]
    # Infer owner from sub_advisors primary_reference.
    for sid, adv in reg.sub_advisors.items():
        if adv.primary_reference == path:
            return sid
    return "all"


def _source_for_ref(path: str) -> str:
    # Pull the "**Source foundation:**" line if present.
    p = ROOT / path
    if not p.exists():
        return ""
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        if line.strip().startswith("**Source foundation:"):
            return line.strip().replace("**Source foundation:**", "").strip()
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="apply changes to skill_registry.json")
    args = ap.parse_args()

    cfg = load_config(ROOT)
    reg = load_registry(cfg)

    on_disk = {f"references/{p.name}" for p in sorted(REFS_DIR.glob("*.md")) if p.name.lower() != "readme.md"}
    registered = {r["path"] for r in reg.references}

    missing = sorted(on_disk - registered)
    orphaned = sorted(registered - on_disk)
    print(f"References on disk:    {len(on_disk)}")
    print(f"References registered: {len(registered)}")
    print(f"Missing from registry: {len(missing)}  -> {missing}")
    print(f"Orphaned in registry:  {len(orphaned)} -> {orphaned}")

    # Verify sub-advisor reference targets exist.
    bad_targets: list[str] = []
    for sid, adv in reg.sub_advisors.items():
        for ref in [adv.primary_reference, *adv.secondary_references]:
            if not (ROOT / ref).exists():
                bad_targets.append(f"{sid} -> {ref}")
    if bad_targets:
        print(f"Sub-advisor references pointing to missing files: {bad_targets}")

    if not missing and not orphaned and not bad_targets:
        print("References index is consistent. No changes needed.")
        return 0

    if not args.write:
        print("\nDry-run only. Re-run with --write to apply fixes.")
        return 1 if (orphaned or bad_targets) else 0

    manifest = json.loads(REGISTRY.read_text(encoding="utf-8-sig"))
    # Drop orphaned.
    manifest["references"] = [r for r in manifest["references"] if r["path"] not in orphaned]
    # Append missing with inferred advisor + source.
    existing = {r["path"] for r in manifest["references"]}
    for path in missing:
        if path in existing:
            continue
        manifest["references"].append({
            "id": Path(path).stem,
            "path": path,
            "advisor": _advisor_for_ref(path, reg),
            "source": _source_for_ref(path),
        })
        existing.add(path)
    manifest["references"].sort(key=lambda r: r["path"])
    REGISTRY.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Updated assets/registry/skill_registry.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())