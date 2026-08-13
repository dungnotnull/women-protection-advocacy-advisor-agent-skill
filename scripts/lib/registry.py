"""Skill registry loader.

Loads and validates the registry manifests under ``assets/registry/``:
the top-level ``skill_registry.json`` plus ``sub_advisors.json``,
``tools.json``, and ``hooks.json``. Every registry object is validated
against its JSON Schema (``assets/schemas/*.schema.json``).

The registry is the single source of truth for which sub-advisors, tools,
hooks, references, and output templates the engine knows about.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import Config
from .validators import validate_instance, SchemaName

try:
    import jsonschema  # type: ignore
    _HAS_JSONSCHEMA = True
except Exception:  # pragma: no cover
    _HAS_JSONSCHEMA = False


class RegistryError(Exception):
    """Raised when the registry is missing, malformed, or inconsistent."""


@dataclass
class SubAdvisor:
    id: str
    name: str
    domain: str
    primary_reference: str
    secondary_references: list[str]
    output_template: str
    intent_keywords: list[str]
    negative_keywords: list[str]
    weight: float
    description: str


@dataclass
class ToolDef:
    name: str
    description: str
    handler: str
    lifecycle: str
    parameters: dict[str, Any]
    returns: dict[str, Any]


@dataclass
class HookDef:
    name: str
    phase: str
    order: int
    description: str
    handler: str
    parameters: dict[str, Any]
    returns: dict[str, Any]
    can_block: bool


@dataclass
class Registry:
    skill: dict[str, Any]
    sub_advisors: dict[str, SubAdvisor] = field(default_factory=dict)
    tools: dict[str, ToolDef] = field(default_factory=dict)
    hooks: dict[str, HookDef] = field(default_factory=dict)
    references: list[dict[str, Any]] = field(default_factory=list)
    guardrails: dict[str, Any] = field(default_factory=dict)
    output_templates: dict[str, Any] = field(default_factory=dict)
    quality_checklist: list[str] = field(default_factory=list)
    raw_manifest: dict[str, Any] = field(default_factory=dict)
    root: Path = field(default_factory=Path)
    knowledge_base: list[dict[str, Any]] = field(default_factory=list)

    def advisor(self, advisor_id: str) -> SubAdvisor:
        if advisor_id not in self.sub_advisors:
            raise RegistryError(f"Unknown sub-advisor id: {advisor_id}")
        return self.sub_advisors[advisor_id]

    def tool(self, name: str) -> ToolDef:
        if name not in self.tools:
            raise RegistryError(f"Unknown tool name: {name}")
        return self.tools[name]

    def hook(self, name: str) -> HookDef:
        if name not in self.hooks:
            raise RegistryError(f"Unknown hook name: {name}")
        return self.hooks[name]

    def reference_for_advisor(self, advisor_id: str) -> list[str]:
        paths: list[str] = []
        adv = self.advisor(advisor_id)
        paths.append(adv.primary_reference)
        paths.extend(adv.secondary_references)
        # de-duplicate while preserving order
        seen: set[str] = set()
        out: list[str] = []
        for p in paths:
            if p not in seen:
                seen.add(p)
                out.append(p)
        return out

    def template_for(self, template_id: str) -> dict[str, Any]:
        if template_id not in self.output_templates:
            raise RegistryError(f"Unknown output template: {template_id}")
        return self.output_templates[template_id]


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise RegistryError(message)


def load_registry(config: Config) -> Registry:
    """Load, schema-validate, and cross-reference the skill registry."""
    root = config.root
    def _g(dotted: str, default: str) -> str:
        v = config.get(dotted, default)
        return v if isinstance(v, str) else default

    paths = {
        "skill_registry": root / _g("registry.skill_registry", "assets/registry/skill_registry.json"),
        "sub_advisors": root / _g("registry.sub_advisors", "assets/registry/sub_advisors.json"),
        "tools": root / _g("registry.tools", "assets/registry/tools.json"),
        "hooks": root / _g("registry.hooks", "assets/registry/hooks.json"),
    }
    schema_paths = {
        "skill_registry": root / _g("schemas.skill_registry", "assets/schemas/skill_registry.schema.json"),
        "sub_advisor": root / _g("schemas.sub_advisor", "assets/schemas/sub_advisor.schema.json"),
        "tool": root / _g("schemas.tool", "assets/schemas/tool.schema.json"),
        "hook": root / _g("schemas.hook", "assets/schemas/hook.schema.json"),
    }
    for label, p in paths.items():
        if not p.exists():
            raise RegistryError(f"Missing registry file for {label}: {p}")

    manifest = _read_json(paths["skill_registry"])
    subs = _read_json(paths["sub_advisors"])
    tools = _read_json(paths["tools"])
    hooks = _read_json(paths["hooks"])

    if _HAS_JSONSCHEMA and config.get("schema_validation", True):
        vr = validate_instance(SchemaName.SKILL_REGISTRY, manifest, root)
        if not vr["valid"]:
            raise RegistryError("skill_registry.json failed schema validation: " + "; ".join(vr["errors"]))
        for s in subs:
            vr = validate_instance(SchemaName.SUB_ADVISOR, s, root)
            if not vr["valid"]:
                raise RegistryError(f"sub_advisor {s.get('id')} failed schema: " + "; ".join(vr["errors"]))
        for t in tools:
            vr = validate_instance(SchemaName.TOOL, t, root)
            if not vr["valid"]:
                raise RegistryError(f"tool {t.get('name')} failed schema: " + "; ".join(vr["errors"]))
        for h in hooks:
            vr = validate_instance(SchemaName.HOOK, h, root)
            if not vr["valid"]:
                raise RegistryError(f"hook {h.get('name')} failed schema: " + "; ".join(vr["errors"]))

    # Cross-reference integrity: every id declared in the manifest must exist.
    sub_ids = {s["id"] for s in subs}
    tool_ids = {t["name"] for t in tools}
    hook_ids = {h["name"] for h in hooks}
    for sid in manifest.get("sub_advisors", []):
        _check(sid in sub_ids, f"skill_registry references unknown sub-advisor: {sid}")
    for tid in manifest.get("tools", []):
        _check(tid in tool_ids, f"skill_registry references unknown tool: {tid}")
    for hid in manifest.get("hooks", []):
        _check(hid in hook_ids, f"skill_registry references unknown hook: {hid}")

    # Reference files must exist on disk.
    for ref in manifest.get("references", []):
        p = root / ref["path"]
        _check(p.exists(), f"Reference file missing: {ref['path']}")

    # Load and validate the knowledge base (research papers).
    kb_path = root / _g("registry.knowledge_base", "assets/registry/knowledge_base.json")
    kb_papers: list[dict[str, Any]] = []
    if kb_path.exists():
        kb = _read_json(kb_path)
        if _HAS_JSONSCHEMA and config.get("schema_validation", True):
            from .validators import SchemaName as _SN
            # knowledge_base has its own schema; validate inline via jsonschema.
            import json as _json
            kb_schema_path = root / _g("schemas.knowledge_base", "assets/schemas/knowledge_base.schema.json")
            if kb_schema_path.exists():
                import jsonschema as _js
                kb_schema = _json.loads(kb_schema_path.read_text(encoding="utf-8-sig"))
                try:
                    _js.validate(instance=kb, schema=kb_schema)
                except _js.ValidationError as exc:
                    raise RegistryError(f"knowledge_base.json failed schema validation: {exc.message}") from exc
        kb_papers = kb.get("papers", [])
        # Cross-reference integrity: referenced files and advisors must exist.
        for pp in kb_papers:
            for ref in pp.get("applied_in", {}).get("references", []):
                _check((root / ref).exists(), f"knowledge_base paper {pp.get('id')} references missing file: {ref}")
            for aid in pp.get("applied_in", {}).get("advisors", []):
                _check(aid in {s["id"] for s in subs}, f"knowledge_base paper {pp.get('id')} references unknown advisor: {aid}")
        ids = [pp.get("id") for pp in kb_papers]
        _check(len(ids) == len(set(ids)), "knowledge_base paper ids must be unique")

    registry = Registry(
        skill=manifest["skill"],
        references=manifest.get("references", []),
        guardrails=manifest.get("guardrails", {}),
        output_templates=manifest.get("output_templates", {}),
        quality_checklist=manifest.get("quality_checklist", []),
        raw_manifest=manifest,
        root=root,
        knowledge_base=kb_papers,
    )
    for s in subs:
        registry.sub_advisors[s["id"]] = SubAdvisor(
            id=s["id"], name=s["name"], domain=s["domain"],
            primary_reference=s["primary_reference"],
            secondary_references=s.get("secondary_references", []),
            output_template=s["output_template"],
            intent_keywords=s["intent_keywords"],
            negative_keywords=s.get("negative_keywords", []),
            weight=float(s.get("weight", 1.0)),
            description=s["description"],
        )
    for t in tools:
        registry.tools[t["name"]] = ToolDef(
            name=t["name"], description=t["description"], handler=t["handler"],
            lifecycle=t.get("lifecycle", "intra"),
            parameters=t.get("parameters", {}), returns=t.get("returns", {}),
        )
    for h in hooks:
        registry.hooks[h["name"]] = HookDef(
            name=h["name"], phase=h["phase"], order=int(h.get("order", 0)),
            description=h["description"], handler=h["handler"],
            parameters=h.get("parameters", {}), returns=h.get("returns", {}),
            can_block=bool(h.get("can_block", False)),
        )

    # Every sub-advisor's output_template must be registered.
    for sid, adv in registry.sub_advisors.items():
        _check(adv.output_template in registry.output_templates or adv.output_template == "redirect",
               f"sub-advisor {sid} uses unregistered output template: {adv.output_template}")
    return registry