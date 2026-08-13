#!/usr/bin/env python3
"""Generate a build manifest describing the packaged skill.

Produces ``assets/registry/build_manifest.json`` (and prints a summary) with:
- skill metadata
- file inventory (paths + sha256 + sizes)
- counts of advisors/tools/hooks/references/templates
- guardrail + quality-checklist summary
- schema-validation status for every registry object

Usage:
    python scripts/generate_manifest.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.config import load_config
from lib.registry import load_registry
from lib.validators import SchemaName, validate_instance

INCLUDED_DIRS = ["assets", "config", "references", "scripts", "hooks", "evaluation"]
INCLUDED_FILES = ["SKILL.md", "CLAUDE.md", "README.md", "PROJECT-detail.md",
                  "DEVELOPMENT-TASK-BY-PHASES.md", "PROJECT-DEVELOPMENT-PHASE-TRACKING.md",
                  "DEVELOPMENT-TRACKING.md", "SECOND-BRAIN-KNOWLEDGE-PAPER.md",
                  "hooks_and_tools.md"]


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _inventory() -> list[dict]:
    files: list[dict] = []
    seen: set[Path] = set()
    for d in INCLUDED_DIRS:
        for p in (ROOT / d).rglob("*"):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if "__pycache__" in rel or rel.endswith(".pyc"):
                    continue
                files.append({"path": rel, "bytes": p.stat().st_size, "sha256": _sha256(p)})
                seen.add(p)
    for name in INCLUDED_FILES:
        p = ROOT / name
        if p.exists():
            files.append({"path": name, "bytes": p.stat().st_size, "sha256": _sha256(p)})
    files.sort(key=lambda f: f["path"])
    return files


def main() -> int:
    cfg = load_config(ROOT)
    reg = load_registry(cfg)

    schema_status: dict[str, dict] = {}
    for name, obj in [
        (SchemaName.SKILL_REGISTRY.value, reg.raw_manifest),
    ]:
        vr = validate_instance(SchemaName(name), obj, ROOT)
        schema_status[name] = {"valid": vr["valid"], "errors": vr["errors"]}

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "skill": reg.skill,
        "counts": {
            "sub_advisors": len(reg.sub_advisors),
            "tools": len(reg.tools),
            "hooks": len(reg.hooks),
            "references": len(reg.references),
            "output_templates": len(reg.output_templates),
            "files": 0,
        },
        "sub_advisors": list(reg.sub_advisors.keys()),
        "tools": list(reg.tools.keys()),
        "hooks": list(reg.hooks.keys()),
        "references": [r["path"] for r in reg.references],
        "output_templates": list(reg.output_templates.keys()),
        "guardrails": reg.guardrails,
        "quality_checklist": reg.quality_checklist,
        "schema_validation": schema_status,
        "files": _inventory(),
    }
    manifest["counts"]["files"] = len(manifest["files"])

    out = ROOT / "assets" / "registry" / "build_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    print(f"  skill: {reg.skill['name']} v{reg.skill['version']}")
    print(f"  advisors={len(reg.sub_advisors)} tools={len(reg.tools)} hooks={len(reg.hooks)} "
          f"references={len(reg.references)} templates={len(reg.output_templates)} files={manifest['counts']['files']}")
    print(f"  schema valid: {all(v['valid'] for v in schema_status.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())