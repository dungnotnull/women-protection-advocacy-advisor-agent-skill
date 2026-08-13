# System Architecture — Women's Protection & Legal Advocacy Advisor

Modular **skill-registry pattern** with a **chain-of-thought router** and **specialized sub-advisors**, orchestrated by a lifecycle **hooks** pipeline and backed by reusable **tools**.

## High-Level Flow

```
User Request (skill_input)
        |
        v
[pre_invoke hook] -- validate envelope (skill_input.schema) + safety_gate tool
        |             \-- if specific/individual/script intent -> build redirect response -> post_invoke
        v
[on_route hook] -- chain-of-thought router scores sub-advisors by intent keywords
        |          \-- selects up to router.max_advisors; fallback = resource_advisor
        v
[on_tool_call hook] wraps tool invocations:
        |   grounding_retrieval  -> loads references/ (progressive disclosure)
        |   context_window_manager -> enforce token budgets (trim/summarize)
        |   schema_validator -> validate intermediate objects
        v
Sub-Advisor(s) generate structured draft sections (named methodology + template)
        |
        v
[post_invoke hook] -- disclaimer_injector + quality_checklist
        |             \-- validate final envelope against skill_output.schema
        v
Structured Response (skill_output)
        |
        (on exception) -> [on_error hook] -> safe redirect response preserving all guardrails
```

## Component Map

```
+---------------------------------------------------------------+
|                        SKILL.md (registry doc)                |
|   name | description | sub-advisors | tools | hooks | refs     |
+---------------------------------------------------------------+
              |                |                |
              v                v                v
   assets/registry/      scripts/lib/       references/
   skill_registry.json   registry.py        01..08 *.md
   sub_advisors.json     config.py
   tools.json            hooks.py
   hooks.json            tools.py
                         router.py
                         validators.py
                         logging_util.py
              |
              v
        config/ (config.yaml + feature_flags.yaml + settings.schema.json)
```

## Sub-Advisor Registry (router candidates)

| id | domain | primary reference | output template |
|---|---|---|---|
| risk_factor_advisor | risk_factors | 01_who_ecological_model.md | risk_factors |
| coercive_control_advisor | abuse_dynamics | 02_cycle_of_violence_coercive_control.md | abuse_dynamics |
| safety_planning_advisor | safety_planning | 03_safety_planning_principles.md | safety_planning |
| legal_framework_advisor | legal | 04_cedaw_and_legal_frameworks.md | legal_framework |
| policy_advisor | policy | 05_gender_equality_policy.md | policy |
| resource_advisor | resources | 06_resource_directory.md | resources |

## Hooks Lifecycle

| phase | order | can_block | role |
|---|---|---|---|
| pre_invoke | 10 | yes | input validation + safety gate |
| on_route | 20 | no | router selection + state update |
| on_tool_call | 30 | no | tool dispatch wrapper + events |
| post_invoke | 40 | no | disclaimer + quality + output schema validation |
| on_error | 50 | yes | graceful fallback (never raw error) |

## Tools

| tool | lifecycle | purpose |
|---|---|---|
| grounding_retrieval | intra | progressive-disclosure reference loading |
| safety_gate | pre | detect specific-situation / script / individual-assessment intent |
| disclaimer_injector | post | enforce standing disclaimer |
| escalation_router | pre | build emergency + professional + resource redirect block |
| context_window_manager | intra | token-budget enforcement (trim/summarize) |
| schema_validator | intra | validate registry/tool/hook/input/output objects |

## Data Contracts (JSON Schemas)

- `assets/schemas/skill_input.schema.json` — request envelope
- `assets/schemas/skill_output.schema.json` — response envelope
- `assets/schemas/skill_registry.schema.json` — registry manifest
- `assets/schemas/sub_advisor.schema.json` — sub-advisor definitions
- `assets/schemas/tool.schema.json` — tool definitions
- `assets/schemas/hook.schema.json` — hook definitions
- `config/settings.schema.json` — runtime config

## Guardrail Enforcement Points

Guardrails are enforced at **three layers** for defense in depth:
1. **pre_invoke** (safety_gate): blocks individual/script intent before generation.
2. **generation** (sub-advisors): only pattern-level content is produced.
3. **post_invoke** (quality checklist): verifies disclaimer, pattern-level, redirect, no-individual-assessment before delivery.
