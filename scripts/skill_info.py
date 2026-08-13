#!/usr/bin/env python3
"""Print skill info: config + registry summary. ``python scripts/skill_info.py``."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib import load_engine


def main() -> int:
    eng = load_engine(ROOT)
    cfg = eng.config
    reg = eng.registry
    info = {
        "skill": reg.skill,
        "sub_advisors": list(reg.sub_advisors.keys()),
        "tools": list(reg.tools.keys()),
        "hooks": list(reg.hooks.keys()),
        "references": [r["path"] for r in reg.references],
        "output_templates": list(reg.output_templates.keys()),
        "guardrails": {k: v.get("enabled") for k, v in reg.guardrails.items()},
        "quality_checklist": reg.quality_checklist,
    }
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())