"""JSON Schema validation helpers used by the registry, tools, and engine.

Schemas live under ``assets/schemas/`` and ``config/settings.schema.json``.
All schema/instance reads use ``utf-8-sig`` so a stray BOM never breaks
parsing.
"""

from __future__ import annotations

import enum
import json
from pathlib import Path
from typing import Any

try:
    import jsonschema  # type: ignore
    _HAS_JSONSCHEMA = True
except Exception:  # pragma: no cover
    _HAS_JSONSCHEMA = False


class SchemaName(str, enum.Enum):
    SKILL_REGISTRY = "skill_registry"
    SUB_ADVISOR = "sub_advisor"
    TOOL = "tool"
    HOOK = "hook"
    SKILL_INPUT = "skill_input"
    SKILL_OUTPUT = "skill_output"
    SETTINGS = "settings"


_SCHEMA_FILES = {
    SchemaName.SKILL_REGISTRY: "assets/schemas/skill_registry.schema.json",
    SchemaName.SUB_ADVISOR: "assets/schemas/sub_advisor.schema.json",
    SchemaName.TOOL: "assets/schemas/tool.schema.json",
    SchemaName.HOOK: "assets/schemas/hook.schema.json",
    SchemaName.SKILL_INPUT: "assets/schemas/skill_input.schema.json",
    SchemaName.SKILL_OUTPUT: "assets/schemas/skill_output.schema.json",
    SchemaName.SETTINGS: "config/settings.schema.json",
}


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def load_schema(name: SchemaName, root: Path) -> dict[str, Any]:
    rel = _SCHEMA_FILES[name]
    p = root / rel
    if not p.exists():
        raise FileNotFoundError(f"Schema not found: {p}")
    return json.loads(_read_text(p))


def validate_instance(name: SchemaName, instance: Any, root: Path) -> dict[str, Any]:
    """Validate ``instance`` against the named schema.

    Returns ``{"valid": bool, "errors": list[str]}``. When ``jsonschema`` is
    unavailable (should not happen in production) the function returns a
    best-effort structural check so callers still get a deterministic result.
    """
    if not _HAS_JSONSCHEMA:
        return _fallback_check(name, instance)
    schema = load_schema(name, root)
    validator = jsonschema.Draft7Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    if not errors:
        return {"valid": True, "errors": []}
    msgs = [
        f"{'/'.join(str(x) for x in err.absolute_path) or '<root>'}: {err.message}"
        for err in errors
    ]
    return {"valid": False, "errors": msgs}


def _fallback_check(name: SchemaName, instance: Any) -> dict[str, Any]:
    """Minimal structural sanity check used only if jsonschema is absent."""
    if not isinstance(instance, dict):
        return {"valid": False, "errors": [f"{name.value}: expected object, got {type(instance).__name__}"]}
    return {"valid": True, "errors": []}