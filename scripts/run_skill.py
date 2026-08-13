#!/usr/bin/env python3
"""Interactive / one-shot CLI for the Women's Protection & Legal Advocacy Advisor.

Usage:
    python scripts/run_skill.py "What are risk factors for IPV?"
    python scripts/run_skill.py --interactive
    python scripts/run_skill.py "..." --json        # emit the full SkillResponse as JSON
    python scripts/run_skill.py "..." --locale EU
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib import load_engine


def _print_text(resp: dict) -> None:
    print(resp["response_text"])
    print("\n---")
    print(f"advisors: {', '.join(resp['advisors_used']) or '-'}")
    print(f"template: {resp['template_used']} | quality: {resp['quality_check']['passed']}")
    if resp["citations"]:
        print(f"citations: {len(resp['citations'])} paper(s)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the Women's Protection & Legal Advocacy Advisor skill.")
    ap.add_argument("prompt", nargs="?", help="One-shot prompt. Omit and use --interactive.")
    ap.add_argument("--interactive", action="store_true", help="Read prompts from stdin until empty/quit.")
    ap.add_argument("--json", action="store_true", help="Emit the full structured SkillResponse as JSON.")
    ap.add_argument("--locale", default="", help="Optional locale/region hint (e.g., US, EU, VN).")
    args = ap.parse_args()

    eng = load_engine(ROOT)

    def run(prompt: str) -> int:
        resp = eng.invoke({
            "user_request": prompt,
            "session_id": "cli",
            "locale_hint": args.locale,
        })
        if args.json:
            print(json.dumps(resp, indent=2, ensure_ascii=False))
        else:
            _print_text(resp)
        return 0 if resp["quality_check"]["passed"] else 1

    if args.interactive:
        print("Women's Protection & Legal Advocacy Advisor — interactive mode (blank line or 'quit' to exit).")
        while True:
            try:
                prompt = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not prompt or prompt.lower() in {"quit", "exit"}:
                break
            run(prompt)
            print()
        return 0

    if not args.prompt:
        ap.error("a prompt is required unless --interactive is given")
    return run(args.prompt)


if __name__ == "__main__":
    raise SystemExit(main())