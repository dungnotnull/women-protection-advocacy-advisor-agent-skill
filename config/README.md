# config/ — Type-Safe Configuration Management

Centralized, validated configuration for the Women's Protection & Legal Advocacy Advisor runtime engine.

## Files

| File | Purpose |
|---|---|
| `config.yaml` | Production-default settings: skill metadata, registry/schema paths, router, hooks ordering, tools, guardrails, output templates, quality checklist, logging. |
| `feature_flags.yaml` | Runtime boolean feature flags (progressive disclosure, strict guardrails, event emission, schema validation, etc.). |
| `settings.schema.json` | JSON Schema (draft-07) validating the loaded config structure. Enforced by `scripts/lib/config.py`. |
| `.env.example` | Environment-variable overrides (copy to project-root `.env`). Env vars override `config.yaml` values. |

## Loading & Override Precedence (highest → lowest)

1. Environment variables (`WPA_*`)
2. `.env` file in project root (if present)
3. `config/feature_flags.yaml` (for flag keys)
4. `config/config.yaml` (production defaults)

## Type Safety

`scripts/lib/config.py`:
- Loads `config.yaml` and `feature_flags.yaml`.
- Validates the merged config against `settings.schema.json` using `jsonschema`.
- Coerces env-var strings to the correct types (booleans, ints, floats).
- Raises `ConfigError` with a precise message on any schema violation or type coercion failure — the engine never runs with an invalid config.

## Usage

```python
from lib.config import load_config
cfg = load_config(project_root=Path("/path/to/skill"))
cfg.skill.name              # -> 'women-protection-advocacy-advisor'
cfg.guardrails.pattern_level_only.enabled  # -> True
cfg.router.max_advisors     # -> 2
```

## Changing Configuration

- For durable changes, edit `config.yaml` / `feature_flags.yaml`.
- For per-environment overrides, use `.env` or exported `WPA_*` variables.
- After changes, run `python scripts/validate_skill.py` to re-validate the full registry + config.
