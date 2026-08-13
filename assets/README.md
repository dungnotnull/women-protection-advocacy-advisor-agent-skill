# assets/ — Schemas, Registry, Diagrams, Templates

Static, versioned resources for the skill engine. Nothing here is executable; everything is consumed by `scripts/lib/`.

## Layout

```
assets/
├── schemas/          # JSON Schema (draft-07) data contracts
│   ├── skill_registry.schema.json
│   ├── sub_advisor.schema.json
│   ├── tool.schema.json
│   ├── hook.schema.json
│   ├── skill_input.schema.json
│   └── skill_output.schema.json
├── registry/         # Skill-registry manifests (the single source of truth)
│   ├── skill_registry.json
│   ├── sub_advisors.json
│   ├── tools.json
│   ├── knowledge_base.json   # research papers -> references/advisors/claims (26 papers)
│   └── hooks.json
├── diagrams/
│   └── architecture.md
└── templates/        # Output templates (one per output_template id)
    ├── risk_factors_template.md
    ├── abuse_dynamics_template.md
    ├── safety_planning_template.md
    ├── legal_framework_template.md
    ├── policy_template.md
    ├── resources_template.md
    └── redirect_template.md
```

## Validation

All registry and schema files are validated by `scripts/validate_skill.py` (and `scripts/lib/validators.py`). The engine refuses to start if any registry object fails its schema.

## Adding a Sub-Advisor

1. Add an entry to `registry/sub_advisors.json` (must satisfy `sub_advisor.schema.json`).
2. Add the advisor id to `registry/skill_registry.json` → `sub_advisors`.
3. Create the reference file under `references/` and add it to `skill_registry.json` → `references`.
4. Add an output template under `assets/templates/` and register it in `skill_registry.json` → `output_templates`.
5. Run `python scripts/validate_skill.py` to confirm the registry is still valid.
