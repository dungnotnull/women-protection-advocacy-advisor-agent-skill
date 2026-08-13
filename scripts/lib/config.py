"""Type-safe configuration management.

Loads ``config/config.yaml`` and ``config/feature_flags.yaml``, applies
``WPA_*`` environment-variable overrides (and an optional project-root
``.env`` file), then validates the merged result against
``config/settings.schema.json`` using ``jsonschema``.

Override precedence (highest -> lowest):
    1. environment variables (WPA_*)
    2. project-root .env file
    3. config/feature_flags.yaml
    4. config/config.yaml

A ``Config`` object exposes typed, attribute-style access via generated
dataclasses, plus a ``get("dotted.path")`` helper.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, make_dataclass
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema  # type: ignore
    _HAS_JSONSCHEMA = True
except Exception:  # pragma: no cover - jsonschema is a declared dependency
    _HAS_JSONSCHEMA = False


class ConfigError(Exception):
    """Raised when configuration is missing, malformed, or schema-invalid."""


def _read_text(path: Path) -> str:
    # utf-8-sig transparently strips a BOM if present.
    return path.read_text(encoding="utf-8-sig")


def _read_env_file(env_path: Path) -> dict[str, str]:
    """Parse a simple KEY=VALUE .env file. Ignores blanks and comments."""
    env: dict[str, str] = {}
    if not env_path.exists():
        return env
    for raw in _read_text(env_path).splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def _coerce(value: str, target: type) -> Any:
    if target is bool:
        return str(value).strip().lower() in {"1", "true", "yes", "on"}
    if target is int:
        try:
            return int(value)
        except ValueError as exc:
            raise ConfigError(f"Cannot coerce {value!r} to int") from exc
    if target is float:
        try:
            return float(value)
        except ValueError as exc:
            raise ConfigError(f"Cannot coerce {value!r} to float") from exc
    return str(value)


# Map of WPA_* env vars to (dotted config path, target type).
_ENV_MAP: dict[str, tuple[str, type]] = {
    "WPA_LOG_LEVEL": ("logging.level", str),
    "WPA_STRUCTURED_LOGGING": ("logging.structured", bool),
    "WPA_LOG_PATH": ("logging.log_path", str),
    "WPA_EVENT_EMISSION": ("hooks.emit_events", bool),
    "WPA_EVENT_LOG_PATH": ("hooks.event_log_path", str),
    "WPA_GUARDRAILS_STRICT_MODE": ("guardrails.pattern_level_only.enabled", bool),
    "WPA_PROGRESSIVE_DISCLOSURE": ("tools.grounding_retrieval.progressive", bool),
    "WPA_MULTI_ADVISOR_FANOUT": ("router.multi_advisor_enabled", bool),
    "WPA_SCHEMA_VALIDATION": ("schema_validation", bool),
    "WPA_VERBOSE_ROUTER_TRACE": ("router.verbose_trace", bool),
    "WPA_TOKEN_SOFT_BUDGET": ("tools.context_window_manager.soft_token_budget", int),
    "WPA_TOKEN_HARD_BUDGET": ("tools.context_window_manager.hard_token_budget", int),
    "WPA_MAX_REFERENCES": ("tools.grounding_retrieval.max_references", int),
    "WPA_MAX_ADVISORS": ("router.max_advisors", int),
    "WPA_FAIL_OPEN_ON_ERROR": ("fail_open_on_error", bool),
}


def _set_dotted(data: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    node = data
    for p in parts[:-1]:
        node = node.setdefault(p, {})
    node[parts[-1]] = value


def _apply_env_overrides(data: dict[str, Any], env: dict[str, str]) -> None:
    for key, (path, target) in _ENV_MAP.items():
        if key in env and env[key] != "":
            _set_dotted(data, path, _coerce(env[key], target))


def _merge_feature_flags(data: dict[str, Any], flags: dict[str, Any]) -> None:
    data.setdefault("feature_flags", {})
    data["feature_flags"].update(flags)
    if "guardrails_strict_mode" in flags:
        _set_dotted(data, "guardrails.pattern_level_only.enabled", bool(flags["guardrails_strict_mode"]))
    if "progressive_disclosure" in flags:
        _set_dotted(data, "tools.grounding_retrieval.progressive", bool(flags["progressive_disclosure"]))
    if "multi_advisor_fanout" in flags:
        _set_dotted(data, "router.multi_advisor_enabled", bool(flags["multi_advisor_fanout"]))
    if "event_emission" in flags:
        _set_dotted(data, "hooks.emit_events", bool(flags["event_emission"]))
    if "structured_logging" in flags:
        _set_dotted(data, "logging.structured", bool(flags["structured_logging"]))
    if "schema_validation" in flags:
        data["schema_validation"] = bool(flags["schema_validation"])
    if "token_budget_guard" in flags:
        _set_dotted(data, "tools.context_window_manager.enabled", bool(flags["token_budget_guard"]))
    if "fail_open_on_error" in flags:
        data["fail_open_on_error"] = bool(flags["fail_open_on_error"])
    if "verbose_router_trace" in flags:
        _set_dotted(data, "router.verbose_trace", bool(flags["verbose_router_trace"]))


def _validate_settings(data: dict[str, Any], schema_path: Path) -> None:
    if not _HAS_JSONSCHEMA or not schema_path.exists():
        return
    import json
    schema_obj = json.loads(_read_text(schema_path))
    try:
        jsonschema.validate(instance=data, schema=schema_obj)
    except jsonschema.ValidationError as exc:
        raise ConfigError(
            f"Config schema validation failed: {exc.message} (at {list(exc.absolute_path)})"
        ) from exc


def _to_dataclass(data: Any) -> Any:
    """Recursively wrap dict nodes in attribute-access dataclasses.

    Fields are declared without defaults (all values are supplied to the
    constructor) so mutable list/dict leaf values are handled cleanly.
    """
    if not isinstance(data, dict):
        return data
    fields_spec: list[tuple[str, type]] = []
    values: dict[str, Any] = {}
    for k, v in data.items():
        fields_spec.append((k, Any))
        values[k] = _to_dataclass(v) if isinstance(v, dict) else v
    cls = make_dataclass("Section", fields_spec)
    return cls(**values)


@dataclass(frozen=True)
class Config:
    """Typed, immutable view of the merged configuration."""
    raw: dict[str, Any] = field(default_factory=dict)
    root: Path = field(default_factory=Path)
    data: Any = None

    def get(self, dotted: str, default: Any = None) -> Any:
        node = self.data
        for part in dotted.split("."):
            if node is None:
                return default
            node = getattr(node, part, None)
        return default if node is None else node


def load_config(project_root: Path, validate: bool = True) -> Config:
    """Load and validate configuration for the given project root."""
    project_root = Path(project_root).resolve()
    cfg_path = project_root / "config" / "config.yaml"
    flags_path = project_root / "config" / "feature_flags.yaml"
    schema_path = project_root / "config" / "settings.schema.json"
    env_path = project_root / ".env"

    if not cfg_path.exists():
        raise ConfigError(f"Missing config file: {cfg_path}")
    data = yaml.safe_load(_read_text(cfg_path)) or {}
    if not isinstance(data, dict):
        raise ConfigError("config.yaml must contain a top-level mapping")

    if flags_path.exists():
        flags = yaml.safe_load(_read_text(flags_path)) or {}
        if not isinstance(flags, dict):
            raise ConfigError("feature_flags.yaml must be a mapping")
        _merge_feature_flags(data, flags)

    env = _read_env_file(env_path)
    for k, v in os.environ.items():
        if k.startswith("WPA_"):
            env[k] = v
    _apply_env_overrides(data, env)

    if validate:
        _validate_settings(data, schema_path)

    # Resolve relative path-like values to absolute under project_root.
    def _resolve_paths(node: Any) -> None:
        if isinstance(node, dict):
            for k, v in list(node.items()):
                if k in {"log_path", "event_log_path"} and isinstance(v, str) and v:
                    p = Path(v)
                    node[k] = str(p if p.is_absolute() else (project_root / p))
                elif isinstance(v, str) and k.endswith("_path") and v and not Path(v).is_absolute():
                    node[k] = str(project_root / v)
                elif isinstance(v, dict):
                    _resolve_paths(v)
    _resolve_paths(data)

    return Config(raw=data, root=project_root, data=_to_dataclass(data))