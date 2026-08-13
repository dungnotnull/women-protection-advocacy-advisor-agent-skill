# Hooks & Tools System — Women's Protection & Legal Advocacy Advisor

Full documentation of the lifecycle hooks, reusable tools, state management,
event emission, and error handling that orchestrate the skill engine.

**Implementation:** `scripts/lib/hooks.py` (hooks) and `scripts/lib/tools.py`
(tools). **Registry manifests:** `assets/registry/hooks.json` and
`assets/registry/tools.json`. **Schemas:** `assets/schemas/hook.schema.json`
and `assets/schemas/tool.schema.json`.

---

## 1. Lifecycle Hooks

Hooks are pure functions taking a `HookContext` (`registry`, `config`,
`logger`, `emit`, `events`) plus per-hook kwargs. The engine runs them in the
order declared in `config.hooks.order`. `pre_invoke` and `on_error` can block
the pipeline; the others are observational/enriching.

### 1.1 pre_invoke — phase: pre_invoke, order 10, can_block: yes

**Purpose:** Validate the request envelope and run the safety gate.

**Parameters:** `{ request: object, config: object }`

**Logic:**
1. Validate `request` against `skill_input.schema.json` (`schema_validator`).
   - On failure: emit `input_validation_failed`, return `should_proceed=false`.
2. Run `tools.safety_gate(user_request)` with the configured enforcement flags.
3. Emit `safety_gate` event with `must_redirect`, `reasons`, `severity_indicators_present`.
4. Return `{ should_proceed, safety, validated_request }`.

**Returns:** `{ should_proceed: bool, safety: object|null, validated_request: object, errors: [] }`

### 1.2 on_route — phase: on_route, order 20, can_block: no

**Purpose:** Run the chain-of-thought router and emit a `methodology_selected` event.

**Logic:** Calls `router.route(...)` with `min_confidence`, `max_advisors`,
`multi_advisor_enabled`, `fallback_advisor`, `verbose` from config. Emits the
decision (advisors, primary, fallback_used, scores).

**Returns:** `RoutingDecision` (`advisors`, `scores`, `rationale`, `fallback_used`, `primary`).

### 1.3 on_tool_call — phase: on_tool_call, order 30, can_block: no

**Purpose:** Wrap each tool invocation: resolve the handler from the registry,
inject `registry`/`root` for tools that need them, capture events, and handle
tool-level errors gracefully (never crash the pipeline).

**Parameters:** `{ tool_name: string, params: object, config: object }`

**Returns:** `{ result: object|null, event: {tool, ok}, error: string|null }`

### 1.4 post_invoke — phase: post_invoke, order 40, can_block: no

**Purpose:** Apply the disclaimer injector, run the quality checklist, and
validate the final output envelope against `skill_output.schema.json`.

**Quality checklist (each must pass):**
- `disclaimer_included`, `methodology_named`, `pattern_level_maintained`,
  `no_individual_assessment`, `professional_redirect_present`,
  `not_presented_as_professional_advice`, `uncertainty_noted_where_applicable`,
  `template_structure_followed`, `references_consulted`, `output_schema_valid`.

**Returns:** `{ response: object, quality_check: object, valid: bool }`

### 1.5 on_error — phase: on_error, order 50, can_block: yes

**Purpose:** Graceful fallback for any unhandled exception. Emits an `error`
event and builds a safe redirect response (template `redirect`) that preserves
**every** guardrail. The user is never shown a raw error.

**Returns:** `{ response: object, event: {type, message} }`

---

## 2. State Management

The `HookContext.events` list accumulates structured events during a single
`invoke()` call and is attached to the final `SkillResponse.events`. State
that must persist across a session (chosen methodology, loaded references,
quality history) can be carried in the `request.context` envelope by the
caller; the engine itself is stateless across invocations.

A canonical session-state shape (for callers who want to thread it):

```json
{
  "skill_name": "women-protection-advocacy-advisor",
  "version": "1.0.0",
  "session": { "session_id": "...", "locale_hint": "US" },
  "execution": { "advisors_used": [], "references_loaded": [], "methodology_named": [] },
  "quality": { "last_passed": true, "history": [] }
}
```

---

## 3. Tools

Each tool is a pure function in `scripts/lib/tools.py`, registered in
`assets/registry/tools.json`. Handlers are resolved by dotted path
(`tools.<name>`) via `resolve_handler`.

### 3.1 grounding_retrieval — lifecycle: intra

**Purpose:** Load reference files for an advisor (progressive disclosure).

**Parameters:** `{ advisor_id: string, topic?: string, max_references?: int (1..5), max_chars_per_reference?: int }`
(`registry` is auto-injected by `on_tool_call`.)

**Returns:** `{ references: [{path, advisor, source, topic, content, chars}], total_chars: int, truncated: bool }`

**Logic:** Reads `registry.reference_for_advisor(advisor_id)`, slices to
`max_references`, truncates each to `max_chars_per_reference` (marking
`truncated`), and returns the content + metadata.

### 3.2 safety_gate — lifecycle: pre

**Purpose:** Detect specific-situation / behavioral-script / individual-assessment / severity intent.

**Parameters:** `{ user_request: string, enforce_pattern_level?: bool, enforce_no_scripts?: bool, enforce_redirect_on_specific?: bool }`

**Returns:** `{ must_redirect: bool, reasons: [], specific_indicators: [], script_indicators: [], assessment_indicators: [], severity_indicators_present: bool, severity_indicators: [] }`

**Indicator sets (in tools.py):**
- `_SPECIFIC_INDICATORS` — "my partner", "my husband", "is my", "should i leave", "am i being abused", ...
- `_SCRIPT_INDICATORS` — "step by step", "exact steps", "how do i manipulate", "script for", ...
- `_INDIVIDUAL_ASSESSMENT_INDICATORS` — "diagnose", "is he an abuser", "score my risk", "predict", ...
- `_SEVERITY_INDICATORS` — "choked", "strangled", "threatened to kill", "weapon", "escalating", ...

`must_redirect = bool(reasons)`. Severity indicators are reported separately so
the redirect can add a "seek validated professional risk assessment" notice.

### 3.3 disclaimer_injector — lifecycle: post

**Purpose:** Ensure the standing disclaimer is present; inject if missing.

**Parameters:** `{ response_text: string, variant?: "standard"|"legal"|"emergency"|"redirect", always_include?: bool }`

**Returns:** `{ response_text: string, disclaimer_included: bool, variant: string }`

**Logic:** If any known disclaimer substring is already present, leave the text
as-is (and report `disclaimer_included=true`). Otherwise prepend the selected
variant as a blockquote. Variants are the single source of truth in
`DISCLAIMERS`.

### 3.4 escalation_router — lifecycle: pre

**Purpose:** Build the emergency + professional + resource redirect block.

**Parameters:** `{ locale_hint?: string, lead_with_emergency?: bool, severity_indicators_present?: bool }`

**Returns:** `{ redirect_text, emergency_block, professional_block, resource_link, locale_hint }`

**Logic:** Assembles, in order: emergency services block (when
`lead_with_emergency`), an elevated-severity notice (when
`severity_indicators_present`) urging a *validated* professional risk
assessment, the professional-guidance block, and the resource-link block
(pointing to `references/06_resource_directory.md` with example hotlines).

### 3.5 context_window_manager — lifecycle: intra

**Purpose:** Estimate token usage and enforce the hard budget by trimming.

**Parameters:** `{ text: string, soft_budget?: int=6000, hard_budget?: int=8000, chars_per_token?: int=4 }`

**Returns:** `{ estimated_tokens: int, trimmed: bool, text: string, chars: int }`

**Logic:** `estimated_tokens = len(text)//chars_per_token`; if it exceeds
`hard_budget`, trims on a paragraph boundary to `hard_budget*chars_per_token`
chars and appends a `[...context trimmed to budget...]` marker.

### 3.6 schema_validator — lifecycle: intra

**Purpose:** Validate any object against a named JSON Schema.

**Parameters:** `{ schema_name: "skill_registry"|"sub_advisor"|"tool"|"hook"|"skill_input"|"skill_output"|"settings", instance: object }`
(`root` is auto-injected.)

**Returns:** `{ valid: bool, errors: [] }` (delegates to `validators.validate_instance`).

---

### 3.7 knowledge_grounding — lifecycle: intra

**Purpose:** Return the research papers (citations) that ground a given sub-advisor's domain, enabling
citation traceability.

**Parameters:** `{ advisor_id: string, max_papers?: int (1..20) }` (`registry` is auto-injected by
`on_tool_call`.)

**Returns:** `{ papers: [{id, citation, year, type, key_finding, grounding}], count: int }`

**Logic:** Filters `registry.knowledge_base` (loaded from `assets/registry/knowledge_base.json`) to
papers whose `applied_in.advisors` contains `advisor_id`, sliced to `max_papers` (default 6). The engine
appends these as a "Research grounding" section in the response and as a `citations[]` field in
`SkillResponse`. Redirect/fallback responses carry `citations: []`.

**Quality check:** `post_invoke` verifies `citations_present` (true for `redirect` template; otherwise
requires `len(citations) > 0`).
## 4. Event Emission

When `hooks.emit_events` is true (default), every hook/tool emits a structured
event appended to `HookContext.events` (and thus to `SkillResponse.events`),
logged as a JSON line, and optionally written to `hooks.event_log_path`.

**Event types:** `input_validation_failed`, `safety_gate`, `methodology_selected`,
`tool_called`, `tool_error`, `quality_check`, `output_validation_failed`, `error`.

**Event shape:** `{ event: string, ts: ISO8601, data: {...} }`.

---

## 5. Error Handling

| Error type | Trigger | Recovery |
|---|---|---|
| Input schema error | request fails `skill_input.schema` | guardrail-preserving redirect |
| Guardrail / safety | `safety_gate.must_redirect` | `escalation_router` redirect (template `redirect`) |
| Tool error | a tool raises | captured by `on_tool_call`; pipeline continues; event `tool_error` |
| Output schema error | final envelope fails `skill_output.schema` | quality_check marked failed; `output_schema_valid=false`; response still delivered |
| Unhandled exception | anything else | `on_error` returns a guardrail-preserving redirect; event `error` |

**Principle:** the engine never fails open into a raw stack trace. With
`fail_open_on_error=false` (default), the user always receives a safe,
disclaimer-bearing, redirect-capable response.

---

## 6. Implementation Notes

- **Deterministic & offline:** no LLM calls; fully reproducible and testable.
- **Defense in depth:** guardrails enforced at pre_invoke, generation, and post_invoke.
- **Auditable routing:** the router's per-advisor scores and rationale are emitted as events.
- **Extensibility:** add a sub-advisor by appending to `sub_advisors.json` + `skill_registry.json` +
  a reference + a template, then run `python scripts/validate_skill.py`. Add a tool by appending to
  `tools.json` + a handler in `tools.py` + registering in `_HANDLERS` + `skill_registry.json`.