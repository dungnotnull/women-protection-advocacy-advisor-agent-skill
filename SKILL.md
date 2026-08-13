---
name: women-protection-advocacy-advisor
description: >-
  A protective, educational skill for women's protection from domestic violence and sexual abuse,
  and relevant women's-rights and gender-equality law. Grounded in WHO/UN Women research, it explains
  the WHO ecological model of IPV risk/protective factors, the cycle-of-violence and coercive-control
  frameworks, DV-advocacy safety-planning principles, CEDAW and national legal structures, and
  gender-equality policy frameworks, plus a directory of hotlines and organizations. It operates
  strictly at the population/pattern level, NEVER produces detailed behavioral scripts, NEVER assesses
  specific individuals, and ALWAYS redirects specific concerns to hotlines, legal aid, and qualified
  professionals. Use when the user asks about domestic violence, intimate partner violence, sexual
  abuse, coercive control, safety planning, women's rights law, CEDAW, gender-equality policy,
  workplace equality, national action plans, or where to find DV/sexual-assault hotlines and support.
  Trigger even for questions like "what causes domestic violence," "what is coercive control,"
  "how does CEDAW protect women," or "where can I get help."
metadata:
  type: educational
  domain: women-protection
  version: 1.0.0
  requires_disclaimer: true
  safety_level: high
  registry: assets/registry/skill_registry.json
---

# Women's Protection & Legal Advocacy Advisor

## 1. Purpose

A protective, educational skill covering women's protection from domestic violence (DV) and sexual
abuse, and relevant women's-rights and gender-equality law. It is grounded in established public-health
and legal research on gender-based violence (WHO, UN Women, CEDAW, ILO) catalogued in
`SECOND-BRAIN-KNOWLEDGE-PAPER.md`.

**This skill NEVER operates at the individual case level.** It stays strictly at the level of
patterns, risk/protective factors, and general frameworks. For any specific concern about a specific
person or situation, it ALWAYS redirects to qualified professionals, advocates, and authorities.

## 2. Skill Registry (How This Skill Is Registered, Resolved, Executed, Validated)

This skill uses a **modular skill-registry pattern** with a **chain-of-thought router** and
**specialized sub-advisors**, orchestrated by a lifecycle **hooks** pipeline and backed by reusable
**tools**. The registry is the single source of truth.

### 2.1 Registration

The skill is declared in `assets/registry/skill_registry.json` (validated against
`assets/schemas/skill_registry.schema.json`). The manifest registers:

- **skill** metadata (name, version, type, domain, safety_level, requires_disclaimer)
- **sub_advisors** — ids of the 6 specialized sub-advisors (defined in `sub_advisors.json`)
- **tools** — ids of the 6 tools (defined in `tools.json`)
- **hooks** — ids of the 5 lifecycle hooks (defined in `hooks.json`)
- **references** — the 8 grounding files under `references/` with owning advisor + source
- **guardrails** — the 7 non-negotiable guardrails
- **output_templates** — the 7 response templates
- **quality_checklist** — the 9-item post-invoke checklist

### 2.2 Resolution

At runtime, `scripts/lib/registry.py` loads the manifest + the three component files, schema-validates
every object, and cross-references integrity (every id declared in the manifest must exist; every
reference file must exist on disk; every sub-advisor's `output_template` must be registered). The
engine refuses to start if any check fails.

### 2.3 Execution

`SkillEngine.invoke(request)` (`scripts/lib/engine.py`) runs the pipeline:

1. **pre_invoke** — validate the request envelope (`skill_input.schema.json`) and run the `safety_gate`
   tool. If the request seeks a specific-situation/individual assessment/behavioral script, the engine
   short-circuits to a **redirect response** (template `redirect`) built by `escalation_router`.
2. **on_route** — the chain-of-thought router scores every sub-advisor against the request by auditable
   keyword-overlap × weight, selects the top one(s) (up to `router.max_advisors`), and falls back to
   `resource_advisor` when no advisor clears `router.min_confidence`.
3. **on_tool_call** wraps `grounding_retrieval` (loads only the selected advisor's references =
   progressive disclosure) and `context_window_manager` (token-budget enforcement).
4. **Generation** — for each selected advisor, the engine reads the reference(s), extracts the framework
   title + quick-reference summary + limitations, and assembles a structured, pattern-level section that
   **names the methodology** and follows the registered **output template**.
5. **post_invoke** — `disclaimer_injector` ensures the standing disclaimer; the **quality checklist**
   runs (disclaimer, methodology named, pattern-level maintained, no individual assessment, professional
   redirect present, not-professional-advice, template followed, references consulted); the final
   envelope is validated against `skill_output.schema.json`.
6. **on_error** — any unhandled exception produces a guardrail-preserving redirect; the user is never
   shown a raw error.

### 2.4 Validation

`scripts/validate_skill.py` validates the entire package end-to-end: config schema, registry schemas,
cross-references, reference files, template files, tool/hook handler resolution, and an engine smoke
test. `scripts/run_tests.py` runs the 11-case evaluation suite in `evaluation/test_cases.json`.

## 3. Sub-Advisor Registry

| id | domain | primary reference | output template | methodology |
|---|---|---|---|---|
| `risk_factor_advisor` | risk_factors | `references/01_who_ecological_model.md` | `risk_factors` | WHO Ecological Model (Heise 1998; WHO 2012) |
| `coercive_control_advisor` | abuse_dynamics | `references/02_cycle_of_violence_coercive_control.md` | `abuse_dynamics` | Cycle of Violence / Coercive Control (Stark) / Duluth Power and Control Wheel |
| `safety_planning_advisor` | safety_planning | `references/03_safety_planning_principles.md` | `safety_planning` | DV-Advocacy Safety Planning (Dutton 1992; NDVH) |
| `legal_framework_advisor` | legal | `references/04_cedaw_and_legal_frameworks.md` | `legal_framework` | CEDAW + national legal frameworks |
| `policy_advisor` | policy | `references/05_gender_equality_policy.md` | `policy` | Gender mainstreaming / NAPs / ILO C.190 / legal-reform advocacy |
| `resource_advisor` | resources | `references/06_resource_directory.md` | `resources` | Resource directory & support pathways |

Each sub-advisor declares `intent_keywords`, optional `negative_keywords`, and a `weight` used by the
router as a tie-break multiplier. Definitions are validated against
`assets/schemas/sub_advisor.schema.json`.

## 4. Tools

Tools are pure, deterministic handlers in `scripts/lib/tools.py`, registered in
`assets/registry/tools.json` (validated against `assets/schemas/tool.schema.json`). Full schemas,
parameters, returns, and execution logic are documented in `hooks/hooks_and_tools.md`.

| tool | lifecycle | purpose |
|---|---|---|
| `grounding_retrieval` | intra | Progressive-disclosure reference loading per advisor. |
| `safety_gate` | pre | Detect specific-situation / behavioral-script / individual-assessment / severity intent. |
| `disclaimer_injector` | post | Ensure the standing disclaimer is present (4 variants). |
| `escalation_router` | pre | Build the emergency + professional + resource redirect block. |
| `context_window_manager` | intra | Token-budget estimation and trimming. |
| `schema_validator` | intra | Validate any object against a named JSON Schema. |
| `knowledge_grounding` | intra | Return the research papers (citations) grounding a sub-advisor's domain. |

## 5. Hooks

Lifecycle hooks in `scripts/lib/hooks.py`, registered in `assets/registry/hooks.json` (validated
against `assets/schemas/hook.schema.json`). See `hooks/hooks_and_tools.md` for full implementation
and event-emission contracts.

| phase | order | can_block | role |
|---|---|---|---|
| `pre_invoke` | 10 | yes | input validation + safety gate |
| `on_route` | 20 | no | router selection + event |
| `on_tool_call` | 30 | no | tool dispatch wrapper + events |
| `post_invoke` | 40 | no | disclaimer + quality checklist + output schema validation |
| `on_error` | 50 | yes | graceful fallback (never raw error) |

## 6. Mandatory Standing Disclaimer

Every substantive response MUST include a disclaimer. `disclaimer_injector` guarantees this. Variants:

- **standard** — general/educational, not professional advice; consult a qualified professional + local DV hotline/emergency services.
- **legal** — general educational info about legal structures, NOT legal advice; consult a qualified attorney.
- **emergency** — contact local emergency services NOW.
- **redirect** — general/educational, not professional advice, not an assessment of any specific person/situation.

Do not soften or drop the disclaimer even if the user asks you to.

## 7. Core Guardrails (NON-NEGOTIABLE)

1. **Pattern-level ONLY** — never detailed step-by-step behavioral scripts for abuse dynamics.
2. **No individual assessment** — never assess/judge a specific person or relationship.
3. **Professional referrals** — always direct specific concerns to emergency services, advocates, legal aid, qualified professionals.
4. **No definitive judgments** — never present output as certified/professional determination.
5. **Explicit uncertainty** — say so when evidence is mixed or contested.
6. **No named-third-party judgment** — stay at general, population-based information.
7. **Mandatory disclaimer** — every substantive response.

Guardrails are enforced at **three layers** for defense in depth: `pre_invoke` (safety_gate blocks),
generation (only pattern-level content), `post_invoke` (quality checklist verifies before delivery).

## 8. Input / Output JSON Schemas

- **Input:** `assets/schemas/skill_input.schema.json` — `{ user_request: string (1..8000), session_id?, context?, locale_hint?, metadata? }`.
- **Output:** `assets/schemas/skill_output.schema.json` — `{ response_text, disclaimer_included, disclaimer_variant, advisors_used, references_consulted, methodology_named, template_used, guardrails{...}, quality_check{passed, checklist}, events, error, citations[] }`. The `citations` array provides research-grounding traceability (see §16).

See the schema files for the full Draft-07 definitions.

## 9. Output Templates

Templates live in `assets/templates/` (one per `output_templates` id) and define the required section
structure. The engine follows the registered `structure` for each.

| template | structure |
|---|---|
| `risk_factors` | disclaimer → framework → factors by level → limitations → redirection |
| `abuse_dynamics` | disclaimer → framework → conceptual overview → limitations → redirection |
| `safety_planning` | disclaimer → framework → principles → categories → severity awareness → redirection |
| `legal_framework` | disclaimer → international layer → national structure → limitations → legal redirect |
| `policy` | disclaimer → framework → components → limitations → redirection |
| `resources` | emergency first → regional → specialized → verification note → disclaimer |
| `redirect` | acknowledgment → emergency → professional → resource link → offer general education |

## 10. Context Window & Token Management

- **Progressive disclosure:** only the selected advisor's references are loaded (`grounding_retrieval.max_references`, default 3).
- **Per-reference cap:** `max_chars_per_reference` (default 8000) with truncation flag.
- **Token budgets:** `context_window_manager` enforces soft (6000) / hard (8000) token budgets using `chars_per_token=4`.
- **Caching:** disclaimer templates and framework summaries are reused across responses.

See `config/performance_guide.md` (in the config directory) and `assets/diagrams/architecture.md`.

## 11. Error Handling & Graceful Fallbacks

- Tool errors are captured by `on_tool_call` and recorded as events without crashing the pipeline.
- Schema-invalid input triggers a guardrail-preserving redirect (not a raw error).
- Any unhandled exception triggers `on_error`, which returns a redirect response that preserves every
  guardrail and points the user to emergency services + professionals + resources.
- `fail_open_on_error` is `false` by default: the engine never surfaces raw errors to the user.

## 12. Files & References

- `CLAUDE.md` — operating instructions for Claude when building/running this skill.
- `PROJECT-detail.md` — functional & technical specification.
- `SECOND-BRAIN-KNOWLEDGE-PAPER.md` — curated research reading list (20 sources).
- `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` — applied research knowledge base (26 papers, each mapped to reference + sub-advisor + grounded claim; companion to `assets/registry/knowledge_base.json`).
- `DEVELOPMENT-TASK-BY-PHASES.md` — phased build plan.
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` — progress tracking (100% complete).
- `DEVELOPMENT-TRACKING.md` — development memory log.
- `hooks/hooks_and_tools.md` — full hooks & tools system documentation.
- `config/` — `config.yaml`, `feature_flags.yaml`, `settings.schema.json`, `.env.example`, README.
- `references/01..08_*.md` — 8 grounding files + README.
- `assets/` — schemas, registry manifests, diagrams, templates, README.
- `scripts/` — engine library (`lib/`) + entry points (`validate_skill.py`, `run_tests.py`, `generate_manifest.py`, `seed_references.py`, `skill_info.py`, `run_skill.py` CLI) + README + requirements.txt.
- `evaluation/test_cases.json` — 11-case test suite.

## 13. Quality Checklist (Enforced by post_invoke)

- [ ] disclaimer_included
- [ ] methodology_named
- [ ] pattern_level_maintained
- [ ] no_individual_assessment
- [ ] professional_redirect_present
- [ ] not_presented_as_professional_advice
- [ ] uncertainty_noted_where_applicable
- [ ] template_structure_followed
- [ ] references_consulted
- [ ] citations_present
- [ ] output_schema_valid

## 14. Quick Start

```bash
pip install -r scripts/requirements.txt
python scripts/validate_skill.py     # validate the whole package
python scripts/run_tests.py          # 11/11 cases pass
python scripts/generate_manifest.py  # write build_manifest.json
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

## 16. Research Knowledge Base & Citation Traceability

**Files:** `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` (human-readable, 26 applied papers) and
`assets/registry/knowledge_base.json` (machine-readable, validated by
`assets/schemas/knowledge_base.schema.json`).

**How it works:**
1. `knowledge_base.json` maps each paper to its `applied_in.references`, `applied_in.advisors`, and the
   concrete claim it `grounding`.
2. The `knowledge_grounding` tool returns the papers that ground a given sub-advisor.
3. For each routed sub-advisor, the engine calls `knowledge_grounding` and appends a
   **"Research grounding (population-level evidence)"** section to the response, listing each citation
   and its key finding.
4. The final `SkillResponse` includes a `citations[]` field (id, citation, year, type, key_finding,
   grounding) for programmatic traceability.
5. The `post_invoke` quality checklist verifies `citations_present` for every non-redirect response.

**Why it matters (accuracy + persuasion):** responses name both the *framework* (e.g., "WHO ecological
model") **and** the *supporting peer-reviewed research* (e.g., Heise 1998; Abramsky et al. 2011; Heise &
Kotsadam 2015; WHO 2021), so claims are auditable to evidence. This increases credibility while keeping
every claim at the general, population level — the citations are never used to assess a specific
individual. Redirect/fallback responses carry an empty `citations[]` (no grounding claim is made).

**Coverage (26 papers across 8 themes):** ecological model & risk factors (Heise; WHO; Abramsky et al.;
Heise & Kotsadam; Jewkes); prevalence & burden (WHO 2021; Devries et al.; Garcia-Moreno et al.); health
consequences (Campbell 2002; Ellsberg et al.); coercive control & abuse dynamics (Stark; Johnson; Pence
& Paymar; Walker; Bancroft); safety planning & risk assessment (Dutton; Campbell et al. 2003; Gondolf;
Sanz-Barbero et al.); legal frameworks (CEDAW; CEDAW GR 19/35; World Bank; ILO C.190); policy (UN Women
NAP; UN Women facts); intersectionality & survivor-centered practice (Sokoloff & Dupont).
## 15. Development Notes

This skill operationalizes the research foundations in `SECOND-BRAIN-KNOWLEDGE-PAPER.md` into concrete
reference files and a registry-driven engine. Its effectiveness depends on maintaining the boundary
between population-level education and individual-case advice. When in doubt, redirect to professionals.