# scripts/ — Automation, Validation, Tests, Tooling

Runnable Python entry points and the reusable engine library (`scripts/lib/`).

## Quick start

```bash
pip install -r scripts/requirements.txt
python scripts/validate_skill.py     # validate config + registry + schemas + smoke test
python scripts/run_tests.py          # run the 11-case evaluation suite
python scripts/generate_manifest.py  # write assets/registry/build_manifest.json
python scripts/seed_references.py    # reconcile references index (dry-run; --write to apply)
python scripts/skill_info.py         # print config + registry summary
python scripts/run_skill.py "What are risk factors for IPV?"   # one-shot CLI
python scripts/run_skill.py --interactive                      # interactive CLI
```

## Files

| File | Purpose |
|---|---|
| `validate_skill.py` | Full-package validation: config schema, registry schemas, cross-refs, reference files, template files, tool/hook handler resolution, engine smoke test. |
| `run_tests.py` | Runs `evaluation/test_cases.json`; asserts routing, guardrails, quality, grounding, and redirects. |
| `generate_manifest.py` | Produces `assets/registry/build_manifest.json` with file inventory (sha256), counts, and schema-validation status. |
| `seed_references.py` | Reconciles `references/*.md` against the registry references index (self-heal). |
| `skill_info.py` | Prints a JSON summary of the loaded skill. |
| `run_skill.py` | One-shot / interactive CLI for running the skill (`--json` for structured output). |
| `requirements.txt` | Runtime deps: PyYAML, jsonschema. |

## `scripts/lib/` — the engine

| Module | Responsibility |
|---|---|
| `config.py` | Load + override + validate `config/` (yaml + flags + env) into typed `Config`. |
| `registry.py` | Load + schema-validate + cross-reference `assets/registry/*.json`. |
| `validators.py` | JSON Schema (Draft-07) validation helpers. |
| `router.py` | Chain-of-thought (auditable) sub-advisor router. |
| `tools.py` | Real tool handlers: grounding_retrieval, safety_gate, disclaimer_injector, escalation_router, context_window_manager, schema_validator. |
| `hooks.py` | Lifecycle hooks: pre_invoke, on_route, on_tool_call, post_invoke, on_error + quality checklist. |
| `engine.py` | `SkillEngine.invoke()` orchestrator + grounded response generation. |
| `logging_util.py` | Structured JSON-line logging with rotation. |

## Design notes

- **No LLM calls.** The engine is fully deterministic and offline-testable.
- **Guardrails enforced at three layers:** pre_invoke (safety_gate), generation (pattern-level only), post_invoke (quality checklist).
- **Graceful degradation:** any unhandled exception triggers `on_error`, which returns a guardrail-preserving redirect — never a raw error.