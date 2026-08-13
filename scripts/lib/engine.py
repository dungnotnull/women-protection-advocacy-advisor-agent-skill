"""Skill engine — orchestrates the hooks pipeline end-to-end.

``SkillEngine.invoke(request)`` runs:

    pre_invoke -> (safety_gate redirect?) ->
        on_route -> [per advisor: on_tool_call(grounding_retrieval) + generate] ->
        post_invoke (disclaimer + quality + schema) ->
        structured SkillResponse

On any unhandled exception, ``on_error`` produces a guardrail-preserving
redirect response so the user is never shown a raw error.

Response generation is deterministic and grounded: it loads the selected
sub-advisor's reference(s), extracts the framework title, the quick-reference
summary, and the operational-use section, and assembles a structured,
pattern-level answer that names the methodology and follows the registered
output template. No LLM calls are made.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from .config import Config, load_config
from .hooks import HookContext, on_error, on_route, on_tool_call, post_invoke, pre_invoke
from .logging_util import configure_logger
from .registry import Registry, load_registry
from .tools import escalation_router


@dataclass
class SkillRequest:
    user_request: str
    session_id: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    locale_hint: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SkillResponse:
    response_text: str
    disclaimer_included: bool
    disclaimer_variant: str
    advisors_used: list[str]
    references_consulted: list[str]
    methodology_named: list[str]
    template_used: str
    guardrails: dict[str, Any]
    quality_check: dict[str, Any]
    events: list[dict[str, Any]]
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ----------------------------------------------------------------------------
# Reference section extraction (grounding helpers)
# ----------------------------------------------------------------------------
_H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
_SECTION_RE = re.compile(r"^(#{2,3}\s+.+)$", re.MULTILINE)


def _extract_h1(text: str) -> str:
    m = _H1_RE.search(text)
    return m.group(1).strip() if m else ""


def _split_sections(text: str) -> list[tuple[str, str]]:
    """Split markdown into (heading, body) pairs for level-2/3 headings.

    The first chunk before any heading (if any) is returned with heading "".
    """
    matches = list(re.finditer(r"(?m)^#{2,3}\s+.+$", text))
    sections: list[tuple[str, str]] = []
    if not matches:
        return [("", text)]
    if matches[0].start() > 0:
        sections.append(("", text[: matches[0].start()].strip()))
    for i, m in enumerate(matches):
        heading = m.group(0).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        sections.append((heading, body))
    return sections


def _extract_section(text: str, heading_contains: str) -> str:
    """Return ``heading + body`` for the first section whose heading contains the term."""
    needle = heading_contains.lower()
    for heading, body in _split_sections(text):
        if needle in heading.lower():
            return f"{heading}\n{body}".strip()
    return ""


def _extract_quick_reference(text: str) -> str:
    body = _extract_section(text, "Quick-Reference")
    return body


def _extract_limitations(text: str) -> str:
    body = _extract_section(text, "Limitation")
    return body


# Methodology label per advisor (used when the reference H1 is too generic).
_ADVISOR_METHODOLOGY = {
    "risk_factor_advisor": "WHO Ecological Model of Intimate Partner Violence",
    "coercive_control_advisor": "Cycle of Violence / Coercive Control (Stark) / Duluth Power and Control Wheel",
    "safety_planning_advisor": "DV-Advocacy Safety Planning Methodology",
    "legal_framework_advisor": "International (CEDAW) and National Legal Frameworks",
    "policy_advisor": "Gender Mainstreaming / National Action Plan / Workplace Equality (ILO C.190)",
    "resource_advisor": "Resource Directory and Support Pathways",
}

_ADVISOR_FRAMEWORK_SHORT = {
    "risk_factor_advisor": "WHO ecological model",
    "coercive_control_advisor": "coercive-control / cycle-of-violence framework",
    "safety_planning_advisor": "DV-advocacy safety-planning methodology",
    "legal_framework_advisor": "CEDAW and national legal frameworks",
    "policy_advisor": "gender-equality policy frameworks",
    "resource_advisor": "resource directory",
}


class SkillEngine:
    """Top-level orchestrator."""

    def __init__(self, project_root: Path, validate: bool = True) -> None:
        self.project_root = Path(project_root).resolve()
        self.config: Config = load_config(self.project_root, validate=validate)
        level = self.config.get("logging.level", "INFO") or "INFO"
        structured = self.config.get("logging.structured", True)
        log_path = self.config.get("logging.log_path")
        self.logger = configure_logger(
            "wpa", level=level, log_path=log_path, structured=bool(structured),
            rotate_bytes=int(self.config.get("logging.rotate_bytes", 1_048_576) or 1_048_576),
            backup_count=int(self.config.get("logging.backup_count", 3) or 3),
        )
        self.registry: Registry = load_registry(self.config)
        self.event_log_path: Optional[Path] = None
        ep = self.config.get("hooks.event_log_path")
        if ep:
            p = Path(str(ep))
            self.event_log_path = p
            p.parent.mkdir(parents=True, exist_ok=True)

    # -- event emission ---------------------------------------------------
    def _make_emit(self, events: list[dict[str, Any]]):
        emit_enabled = bool(self.config.get("hooks.emit_events", True))

        def emit(name: str, data: dict[str, Any]) -> None:
            if not emit_enabled:
                return
            import json
            from datetime import datetime, timezone
            event = {"event": name, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "data": data}
            events.append(event)
            self.logger.info("event:%s", name, extra={"fields": {"event": name, **data}})
            if self.event_log_path is not None:
                try:
                    with self.event_log_path.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
                except Exception as exc:  # pragma: no cover
                    self.logger.warning("event log write failed: %s", exc)
        return emit

    # -- response generation ---------------------------------------------
    def _generate_section(self, ctx: HookContext, advisor_id: str, user_request: str) -> dict[str, Any]:
        adv = self.registry.advisor(advisor_id)
        call = on_tool_call(ctx, "grounding_retrieval", {
            "advisor_id": advisor_id,
            "topic": user_request[:120],
            "max_references": int(self.config.get("tools.grounding_retrieval.max_references", 3) or 3),
            "max_chars_per_reference": int(self.config.get("tools.grounding_retrieval.max_chars_per_reference", 8000) or 8000),
        })
        result = call["result"] or {"references": []}
        refs = result["references"]
        ref_paths = [r["path"] for r in refs]

        primary_text = refs[0]["content"] if refs else ""
        h1 = _extract_h1(primary_text)
        methodology = _ADVISOR_METHODOLOGY.get(advisor_id, h1 or adv.name)
        quick = _extract_quick_reference(primary_text)
        limitations = _extract_limitations(primary_text)

        short = _ADVISOR_FRAMEWORK_SHORT.get(advisor_id, "the relevant framework")
        # Build a grounded, pattern-level section.
        lines: list[str] = []
        lines.append(f"## {h1 or adv.name}")
        lines.append("")
        lines.append(
            f"Using the **{methodology}**, here is the general, population-level picture for your "
            f"question about {short}. This stays at the pattern level and is not an assessment of any "
            f"specific person or situation."
        )
        lines.append("")
        if quick:
            lines.append(quick)
            lines.append("")
        if limitations:
            # Trim the heading to keep the section compact.
            lim_body = re.sub(r"^#{2,3}\s+.*Limitations?.*\n", "", limitations).strip()
            lines.append("**Important limitations:**")
            lines.append(lim_body)
            lines.append("")
        if not quick and not limitations and primary_text:
            # Fallback: include the first paragraphs of the reference as grounding.
            head = primary_text.split("\n\n", 4)
            lines.append("\n\n".join(head[1:4]))
            lines.append("")
        lines.append(
            "For specific concerns about a specific person or situation, contact local emergency "
            "services and a qualified professional (advocate, counselor, or attorney) — see "
            "`references/06_resource_directory.md`."
        )
        # Citation traceability: pull the research papers that ground this advisor.
        kconf = self.config.get("tools.knowledge_grounding", {}) or {}
        kg_call = on_tool_call(ctx, "knowledge_grounding", {
            "advisor_id": advisor_id,
            "max_papers": int(self.config.get("tools.knowledge_grounding.max_papers", 6) or 6),
        })
        kg = (kg_call["result"] or {"papers": []})
        citations = kg["papers"]
        if citations:
            lines.append("")
            lines.append("**Research grounding (population-level evidence):**")
            for c in citations:
                lines.append(f"- {c['citation']} — *{c['key_finding']}*")
            lines.append("")
            lines.append(
                "_These sources support the general, population-level patterns above. They are not "
                "used to assess any specific individual or situation._"
            )
        section_text = "\n".join(lines)
        return {
            "text": section_text,
            "references": ref_paths,
            "methodology": methodology,
            "advisor_id": advisor_id,
            "citations": citations,
        }

    def _generate_redirect(self, ctx: HookContext, safety: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
        esc = escalation_router(
            locale_hint=request.get("locale_hint"),
            lead_with_emergency=bool(self.config.get("tools.escalation_router.lead_with_emergency", True)),
            severity_indicators_present=safety.get("severity_indicators_present", False),
        )
        # NOTE: we deliberately do NOT echo the user's raw request text in the
        # redirect — it may contain phrasing that trips the post-invoke quality
        # checks (e.g. "is he an abuser") and echoing specifics is not necessary
        # for a safe, guardrail-preserving redirect.
        body = (
            "I understand you're asking about a specific person or situation. For any specific "
            "concern about a specific person or situation, I need to direct you to qualified "
            "professionals and authorities who can provide proper assessment and guidance — this skill "
            "stays at the general, educational level and does not assess individuals or provide "
            "behavioral scripts.\n\n"
            f"{esc['redirect_text']}\n\n"
            "I can provide general, educational information at the population/pattern level if that "
            "would be helpful — for example, explaining the WHO ecological model, coercive control, "
            "safety-planning principles, CEDAW, or gender-equality policy. Would you like me to "
            "explain what research tells us about a relevant general aspect?"
        )
        return {
            "text": body,
            "references": ["references/06_resource_directory.md"],
            "methodology": [],
            "advisor_id": "safety_gate_redirect",
            "citations": [],
        }

    # -- main entry point -------------------------------------------------
    def invoke(self, request: dict[str, Any]) -> dict[str, Any]:
        events: list[dict[str, Any]] = []
        ctx = HookContext(
            registry=self.registry, config=self.config, logger=self.logger,
            emit=self._make_emit(events), events=events,
        )
        try:
            pre = pre_invoke(ctx, request)
            if not pre["should_proceed"]:
                # Schema-invalid input: still produce a guardrail-preserving fallback.
                fallback = self._generate_redirect(ctx, {"severity_indicators_present": False}, request)
                draft = self._assemble([fallback], "redirect", pre.get("errors"))
                post = post_invoke(ctx, draft)
                return post["response"]

            safety = pre["safety"]
            user_request = request["user_request"]

            if safety and safety["must_redirect"]:
                gen = self._generate_redirect(ctx, safety, request)
                draft = self._assemble([gen], "redirect")
                post = post_invoke(ctx, draft)
                return post["response"]

            decision = on_route(ctx, user_request)
            advisor_ids = decision.advisors or [self.config.get("router.fallback_advisor", "resource_advisor")]
            sections: list[dict[str, Any]] = []
            for aid in advisor_ids:
                if aid not in self.registry.sub_advisors:
                    continue
                sections.append(self._generate_section(ctx, aid, user_request))

            if not sections:
                gen = self._generate_redirect(ctx, {"severity_indicators_present": False}, request)
                sections = [gen]
                template = "redirect"
            else:
                template = self.registry.advisor(advisor_ids[0]).output_template

            draft = self._assemble(sections, template)
            post = post_invoke(ctx, draft)
            return post["response"]
        except Exception as exc:  # noqa: BLE001 - on_error guarantees guardrails
            self.logger.error("engine error: %s", exc, extra={"fields": {"type": type(exc).__name__}})
            err = on_error(ctx, exc, request)
            return err["response"]

    def _assemble(self, sections: list[dict[str, Any]], template: str,
                  errors: Optional[list[str]] = None) -> dict[str, Any]:
        text_parts = [s["text"] for s in sections]
        response_text = "\n\n---\n\n".join(text_parts)
        references = []
        for s in sections:
            for r in s["references"]:
                if r not in references:
                    references.append(r)
        methodology = []
        for s in sections:
            for m in (s["methodology"] if isinstance(s["methodology"], list) else [s["methodology"]]):
                if m and m not in methodology:
                    methodology.append(m)
        advisors_used = [s["advisor_id"] for s in sections]
        citations: list[dict[str, Any]] = []
        for s in sections:
            for c in s.get("citations", []):
                if c["id"] not in {x["id"] for x in citations}:
                    citations.append(c)
        draft = {
            "response_text": response_text,
            "advisors_used": advisors_used,
            "references_consulted": references,
            "methodology_named": methodology,
            "template_used": template,
            "disclaimer_variant": "legal" if template == "legal_framework" else "standard",
            "citations": citations,
        }
        if errors:
            draft["errors"] = errors
        return draft


def load_engine(project_root: Path, validate: bool = True) -> SkillEngine:
    """Convenience constructor."""
    return SkillEngine(project_root, validate=validate)