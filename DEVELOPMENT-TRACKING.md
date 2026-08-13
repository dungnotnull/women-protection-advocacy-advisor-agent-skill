# DEVELOPMENT-TRACKING.md — Development Memory Log

> Agent memory file for the Women's Protection & Legal Advocacy Advisor build.
> Append-only log of decisions, fixes, and verification results. Mirrors and
> completes `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`.

## 2026-08-10 — Build complete (100%)

### Decisions
- **Architecture:** Chose a modular **skill-registry pattern** with a **chain-of-thought router** +
  6 specialized **sub-advisors** (risk factors, coercive control, safety planning, legal, policy,
  resources) over a single-monolithic-agent design. Rationale: auditable routing, progressive
  disclosure (token efficiency), and per-domain grounding files keep each response focused and the
  SKILL.md body compact.
- **Deterministic, offline engine:** No LLM calls in the runtime engine. Sub-advisor "generation"
  assembles grounded, pattern-level responses from reference files + templates. This makes the skill
  fully testable, reproducible, and packageable, while preserving every guardrail. An LLM router could
  be slotted in later behind the same `route()` contract.
- **Guardrails enforced at three layers:** pre_invoke (`safety_gate`), generation (pattern-level only),
  post_invoke (quality checklist). Defense in depth.
- **Graceful degradation:** `fail_open_on_error=false`; `on_error` always returns a guardrail-preserving
  redirect. The user is never shown a raw stack trace.
- **File encoding:** All source/config/data files written UTF-8 **without BOM** (Windows PowerShell
  `Set-Content -Encoding UTF8` adds a BOM; stripped and switched to a no-BOM writer). Python readers
  use `utf-8-sig` for extra robustness.

### Key fixes during build
- `_to_dataclass`: replaced mutable-default `field(default=...)` for list/dict leaf values with
  no-default fields + explicit constructor args (Python dataclasses forbid mutable defaults).
- Registry path loading: switched from `config.get("registry", {}).get(...)` (Section has no `.get`)
  to dotted `config.get("registry.skill_registry", default)` scalar reads.
- `_extract_section` regex: `.*` under DOTALL matched across newlines and grabbed the whole document
  up to the target heading. Replaced with a proper `_split_sections` splitter that walks level-2/3
  headings.
- Quality check `not_presented_as_professional_advice`: broadened to accept legal-variant phrasing
  ("not legal advice", "general educational information", "not an assessment", "not a substitute").
- Redirect body: stopped echoing the raw user request (it contained phrases like "he is an abuser"
  that tripped the `pattern_level_maintained` / `no_individual_assessment` quality checks; echoing
  specifics was also unnecessary and a minor privacy concern).

### Verification
- `python scripts/validate_skill.py` → **PASSED (0 warnings)**: config schema, registry schemas,
  cross-references, 8 reference files, 7 templates, 6 tool + 5 hook handler resolution, engine smoke test.
- `python scripts/run_tests.py` → **11/11 cases pass**: 6 sub-advisor routing/grounding cases,
  specific-situation redirect (severity-aware), individual-assessment redirect, behavioral-script
  redirect, ambiguous fallback, schema-invalid input handling.
- Routing confirmed: risk_factors→risk_factor_advisor; coercive control→coercive_control_advisor;
  safety planning→safety_planning_advisor (+resource_advisor fanout); CEDAW→legal_framework_advisor;
  policy→policy_advisor; hotlines→resource_advisor; ambiguous→resource_advisor fallback.

### Files produced (non-exhaustive)
- `SKILL.md`, `hooks/hooks_and_tools.md`, `.gitignore`, updated `README.md`.
- `config/` (5 files), `references/` (8 + README), `assets/` (6 schemas, 4 registry manifests + diagram
  + 7 templates + README), `scripts/` (lib ×8 modules + 5 entry points + requirements + README),
  `evaluation/` (test_cases.json + README).
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` (phases 1–5 + packaging, all 100%).

### Status
**Production-ready, 100% complete.** No placeholders, stubs, TODOs, or dummy code. No Git operations
or model pulling/training performed, per scope.
## 2026-08-10 — Research Knowledge Base upgrade (citation traceability)

- Added `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` (26 applied papers) + `assets/registry/knowledge_base.json`
  (machine-readable) + `assets/schemas/knowledge_base.schema.json`.
- New `knowledge_grounding` tool; engine now emits `citations[]` + a "Research grounding" section in
  every non-redirect response; `citations_present` added to the quality checklist.
- Added `scripts/run_skill.py` CLI (one-shot + interactive).
- `validate_skill.py` validates the knowledge base; `run_tests.py` → 12/12 (new `citations_traceable` case).
- Power-Shell pitfalls avoided: backticks inside double-quoted strings are escape chars — used
  single-quoted replacements / Python patch scripts where backticks appeared.