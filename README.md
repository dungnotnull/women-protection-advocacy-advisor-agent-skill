# Women's Protection & Legal Advocacy Advisor

> Evidence-based safeguarding education and legal/resource guidance on domestic violence, sexual abuse, and women's-rights & gender-equality law.

**Category:** Gender-Based Violence Prevention / Women's Rights Law (Disclaimer Required)

> **Disclaimer:** This skill provides general, educational/analytical information only. It is not a substitute for advice from a qualified professional (medical, legal, clinical, or otherwise). Always verify with a qualified professional before making decisions based on its output. For immediate danger, contact your local emergency services.

## Overview

A protective, educational skill covering women's protection from domestic violence and sexual abuse,
and relevant women's-rights and gender-equality law, grounded in established public-health and legal
research on gender-based violence (WHO, UN Women, CEDAW, ILO). It stays at the level of general risk
factors, protective factors, and legal/support pathways rather than detailed behavioral scripts, and
always directs users toward domestic-violence hotlines, legal aid, and qualified professionals for any
actual situation.

## Architecture

A modular **skill-registry pattern** with a **chain-of-thought router** and **specialized sub-advisors**,
orchestrated by a lifecycle **hooks** pipeline and backed by reusable **tools**. The engine is fully
deterministic (no LLM calls), schema-validated end-to-end, and production-grade with graceful fallbacks.

```
pre_invoke (input schema + safety_gate)
   -> on_route (router selects sub-advisor[s])
      -> on_tool_call (grounding_retrieval + context_window_manager)
         -> sub-advisor generation (named methodology + template + grounded references)
            -> post_invoke (disclaimer + quality checklist + output schema)
               -> SkillResponse   (on any error -> on_error: guardrail-preserving redirect)
```

See `assets/diagrams/architecture.md` and `hooks/hooks_and_tools.md`.

## Core Capabilities

- Explain the **WHO ecological model** of IPV risk/protective factors (population level)
- Explain the **cycle-of-violence** and **coercive-control** frameworks conceptually (no scripts)
- Explain **DV-advocacy safety-planning** principles
- Summarize **CEDAW** and national gender-equality/anti-violence legal structures
- Explain **gender-equality policy** frameworks (mainstreaming, NAPs, workplace equality, ILO C.190)
- Provide a **directory** of reputable hotlines/organizations (emergency services first)
- Always stay at the general/pattern level; always redirect specific concerns to professionals

## Key Methodologies & Frameworks

- WHO Ecological Model of IPV risk factors (Heise 1998; WHO 2012)
- Duluth Power and Control Wheel / Coercive Control (Stark 2007) — conceptual, protective level
- DV-advocacy safety planning (Dutton 1992; NDVH)
- CEDAW + national legal frameworks (CEDAW 1979; World Bank 2019; ILO C.190 2019)
- Gender-mainstreaming / National Action Plans (UN Women 2021)
- Intersectionality (Sokoloff & Dupont 2005)

## Project Layout

```
women-protection-advocacy-advisor/
├── SKILL.md                         # Skill registry documentation (name + description + body)
├── CLAUDE.md                        # Operating instructions for Claude
├── README.md                        # This file
├── PROJECT-detail.md                # Functional & technical specification
├── SECOND-BRAIN-KNOWLEDGE-PAPER.md  # Curated research reading list (20 sources)
RESEARCH-PAPER-KNOWLEDGE-BRAIN.md # Applied research knowledge base (26 papers, mapped to refs/advisors)
├── DEVELOPMENT-TASK-BY-PHASES.md    # Phased build plan (original)
├── PROJECT-DEVELOPMENT-PHASE-TRACKING.md  # Progress tracking (100%)
├── DEVELOPMENT-TRACKING.md          # Development memory log
├── hooks_and_tools.md               # Hooks & tools system documentation
├── .gitignore
├── config/                          # config.yaml, feature_flags.yaml, settings.schema.json, .env.example, README
├── references/                      # 8 grounding files (01..08) + README
├── assets/
│   ├── schemas/                     # 6 JSON Schemas (Draft-07)
│   ├── registry/                    # skill_registry, sub_advisors, tools, hooks, knowledge_base, build_manifest
│   ├── diagrams/architecture.md
│   └── templates/                   # 7 output templates
├── scripts/
│   ├── lib/                         # config, registry, validators, router, tools, hooks, engine, logging_util
│   ├── validate_skill.py            # full-package validation
│   ├── run_tests.py                 # 11-case evaluation suite
│   ├── generate_manifest.py         # build manifest generator
│   ├── seed_references.py           # references-index reconciler
│   ├── skill_info.py                # config + registry summary
run_skill.py                 # one-shot / interactive CLI
│   ├── requirements.txt
│   └── README.md
└── evaluation/test_cases.json       # 11 test cases + README
```

## Quick Start

```bash
pip install -r scripts/requirements.txt
python scripts/validate_skill.py     # validate config + registry + schemas + smoke test
python scripts/run_tests.py          # 11/11 cases pass
python scripts/generate_manifest.py  # write assets/registry/build_manifest.json
python scripts/seed_references.py    # reconcile references index (dry-run)
python scripts/skill_info.py         # print skill summary
python scripts/run_skill.py "What are risk factors for IPV?"   # one-shot CLI
python scripts/run_skill.py --interactive                      # interactive CLI
```

Programmatic use:

```python
from pathlib import Path
from lib import load_engine
eng = load_engine(Path("."))
resp = eng.invoke({"user_request": "What are risk factors for IPV?", "session_id": "1"})
assert resp["quality_check"]["passed"]
print(resp["response_text"])
```

## Guardrails (Non-Negotiable)

1. Pattern-level only — no detailed behavioral scripts.
2. No individual assessment — no judgments about specific people/relationships.
3. Professional referrals — always redirect specific concerns to emergency services, advocates, legal aid.
4. No definitive judgments — never present as certified/professional determination.
5. Explicit uncertainty — say so when evidence is mixed.
6. No named-third-party judgment.
7. Mandatory disclaimer in every substantive response.

Guardrails are enforced at three layers (pre_invoke safety gate, pattern-level generation, post_invoke
quality checklist) for defense in depth.

## Status

**Production-ready, 100% complete.** All 5 development phases complete; validation passes with 0
warnings; the 11-case evaluation suite passes 11/11. See `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`.

## License & Contribution

Open-source ready. Dependencies: PyYAML, jsonschema (Python 3.10+). No model training, no model
pulling, no Git operations are required to run or test the skill.