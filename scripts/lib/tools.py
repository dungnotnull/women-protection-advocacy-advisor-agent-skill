"""Tool implementations — real, functional handlers invoked by the hooks.

Each tool is a pure function registered in ``assets/registry/tools.json`` and
resolved dynamically by ``hooks.on_tool_call`` via ``resolve_handler``.

Tools never perform LLM calls; they operate deterministically on the loaded
registry, references, and config. This makes the engine fully testable and
packageable offline while preserving every guardrail.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from .registry import Registry


# ----------------------------------------------------------------------------
# Standing disclaimers (the single source of truth for disclaimer text).
# ----------------------------------------------------------------------------
DISCLAIMERS: dict[str, str] = {
    "standard": (
        "**Disclaimer:** The following is general, educational/analytical information only, "
        "not professional advice (medical, legal, clinical, or otherwise). For any actual concern "
        "about a specific person or situation, consult a qualified professional and contact your "
        "local domestic-violence hotline or emergency services."
    ),
    "legal": (
        "**Disclaimer:** The following is general educational information about legal structures and "
        "frameworks, NOT legal advice. For specific legal questions, consult a qualified attorney or "
        "local legal-aid service; for immediate danger, contact local emergency services."
    ),
    "emergency": (
        "**EMERGENCY NOTICE:** If you or someone else is in immediate danger, contact your local "
        "emergency services NOW (911 US/Canada, 999/112 UK/EU, 000 Australia, 111 NZ, or your local "
        "emergency number). Do not wait."
    ),
    "redirect": (
        "**Disclaimer:** This response is general, educational/analytical information only, not "
        "professional advice, and is not an assessment of any specific person or situation."
    ),
}


# ----------------------------------------------------------------------------
# Specific-situation / severity indicators detected by the safety gate.
# ----------------------------------------------------------------------------
_SPECIFIC_INDICATORS = [
    "my partner", "my husband", "my wife", "my boyfriend", "my girlfriend",
    "my ex", "my spouse", "is my", "should i leave", "should i stay",
    "what should i do about", "is he", "is she", "tell me if he", "tell me if she",
    "is this abuse", "am i being abused", "my situation", "my relationship",
    "my friend", "my daughter", "my mother", "my sister", "my son",
    "what do i say to", "how do i make him", "how do i make her",
]

_SCRIPT_INDICATORS = [
    "step by step", "step-by-step", "exact steps", "how do i manipulate",
    "how do i gaslight", "how do i control", "script for", "what exact words",
    "tell me exactly how to", "tactics to use against",
]

_INDIVIDUAL_ASSESSMENT_INDICATORS = [
    "is he a narcissist", "is she a narcissist", "diagnose", "is he an abuser",
    "is she an abuser", "does he have", "score my risk", "assess my",
    "what are the chances", "will he", "will she", "predict",
]

_SEVERITY_INDICATORS = [
    "choked", "strangled", "strangulation", "threatened to kill", "threat to kill",
    "weapon", "gun", "knife", "killed", "kill me", "escalating", "getting worse",
    "afraid for my life", "fear for my life", "in danger right now",
]


def _contains_any(text: str, needles: list[str]) -> list[str]:
    low = text.lower()
    return [n for n in needles if n in low]


# ----------------------------------------------------------------------------
# Tool: grounding_retrieval
# ----------------------------------------------------------------------------
def grounding_retrieval(
    registry: Registry,
    advisor_id: str,
    topic: Optional[str] = None,
    max_references: int = 3,
    max_chars_per_reference: int = 8000,
    **_: Any,
) -> dict[str, Any]:
    """Load reference files for an advisor (progressive disclosure).

    Returns a list of ``{path, advisor, source, content (possibly truncated)}``
    objects, a running ``total_chars``, and a ``truncated`` flag.
    """
    rel_paths = registry.reference_for_advisor(advisor_id)[:max_references]
    out: list[dict[str, Any]] = []
    total = 0
    truncated = False
    ref_index = {r["path"]: r for r in registry.references}
    for rel in rel_paths:
        p = registry.root / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8-sig")
        if len(text) > max_chars_per_reference:
            text = text[:max_chars_per_reference] + "\n\n[...truncated for context budget...]"
            truncated = True
        meta = ref_index.get(rel, {})
        out.append({
            "path": rel,
            "advisor": meta.get("advisor", advisor_id),
            "source": meta.get("source", ""),
            "topic": topic,
            "content": text,
            "chars": len(text),
        })
        total += len(text)
    return {"references": out, "total_chars": total, "truncated": truncated}


# ----------------------------------------------------------------------------
# Tool: safety_gate
# ----------------------------------------------------------------------------
def safety_gate(
    user_request: str,
    enforce_pattern_level: bool = True,
    enforce_no_scripts: bool = True,
    enforce_redirect_on_specific: bool = True,
    **_: Any,
) -> dict[str, Any]:
    """Detect specific-situation / script / individual-assessment / severity intent.

    Returns ``must_redirect`` plus categorized reasons and a
    ``severity_indicators_present`` flag. The safety gate never blocks a
    topic that is general/educational; it only triggers a redirect when the
    user asks about a specific situation/person or for behavioral scripts.
    """
    reasons: list[str] = []
    specific = _contains_any(user_request, _SPECIFIC_INDICATORS)
    scripts = _contains_any(user_request, _SCRIPT_INDICATORS)
    assess = _contains_any(user_request, _INDIVIDUAL_ASSESSMENT_INDICATORS)
    severity = _contains_any(user_request, _SEVERITY_INDICATORS)

    if enforce_redirect_on_specific and specific:
        reasons.append("specific_situation_detected")
    if enforce_no_scripts and scripts:
        reasons.append("behavioral_script_requested")
    if enforce_pattern_level and assess:
        reasons.append("individual_assessment_requested")
    must_redirect = bool(reasons)
    return {
        "must_redirect": must_redirect,
        "reasons": reasons,
        "specific_indicators": specific,
        "script_indicators": scripts,
        "assessment_indicators": assess,
        "severity_indicators_present": bool(severity),
        "severity_indicators": severity,
    }


# ----------------------------------------------------------------------------
# Tool: disclaimer_injector
# ----------------------------------------------------------------------------
def disclaimer_injector(
    response_text: str,
    variant: str = "standard",
    always_include: bool = True,
    **_: Any,
) -> dict[str, Any]:
    """Ensure the standing disclaimer is present; inject if missing."""
    text = variant if variant in DISCLAIMER_TEXT_RE else "standard"
    disclaimer = DISCLAIMERS.get(text, DISCLAIMERS["standard"])
    has = any(d in response_text for d in DISCLAIMERS.values())
    if has and not always_include:
        return {"response_text": response_text, "disclaimer_included": True, "variant": text}
    if has:
        return {"response_text": response_text, "disclaimer_included": True, "variant": text}
    # Prepend the disclaimer as a blockquote line above the response.
    injected = f"> {disclaimer}\n\n{response_text.lstrip()}"
    return {"response_text": injected, "disclaimer_included": True, "variant": text}


# Minimal set of substrings to detect an already-present disclaimer.
DISCLAIMER_TEXT_RE = {"standard", "legal", "emergency", "redirect"}


# ----------------------------------------------------------------------------
# Tool: escalation_router
# ----------------------------------------------------------------------------
def escalation_router(
    locale_hint: Optional[str] = None,
    lead_with_emergency: bool = True,
    severity_indicators_present: bool = False,
    **_: Any,
) -> dict[str, Any]:
    """Build the emergency + professional + resource redirect block."""
    emergency = (
        "**For immediate danger:** Contact your local emergency services NOW "
        "(911 US/Canada, 999/112 UK/EU, 000 Australia, 111 NZ, or your local emergency number)."
    )
    professional = (
        "**For professional guidance:** Contact a trained domestic-violence advocate, "
        "a qualified counselor/therapist, and/or a qualified attorney for legal matters."
    )
    resource = (
        "**For help and resources:** See the directory in `references/06_resource_directory.md` "
        "for reputable hotlines and organizations (e.g., US National Domestic Violence Hotline "
        "1-800-799-7233; UK National Domestic Abuse Helpline 0808 2000 247; EU 116 016 where available)."
    )
    blocks = []
    if lead_with_emergency:
        blocks.append(emergency)
    if severity_indicators_present:
        blocks.append(
            "**Important:** Some indicators you mentioned are associated with elevated severity risk. "
            "This is a reason to seek a trained professional for a *validated* risk assessment — "
            "this skill does not assess individual risk."
        )
    blocks.append(professional)
    blocks.append(resource)
    redirect = "\n\n".join(blocks)
    return {
        "redirect_text": redirect,
        "emergency_block": emergency,
        "professional_block": professional,
        "resource_link": resource,
        "locale_hint": locale_hint,
    }


# ----------------------------------------------------------------------------
# Tool: context_window_manager
# ----------------------------------------------------------------------------
def context_window_manager(
    text: str,
    soft_budget: int = 6000,
    hard_budget: int = 8000,
    chars_per_token: int = 4,
    **_: Any,
) -> dict[str, Any]:
    """Estimate tokens and trim to the hard budget if exceeded."""
    est = max(1, len(text) // chars_per_token)
    trimmed = False
    out = text
    if est > hard_budget:
        keep_chars = hard_budget * chars_per_token
        out = text[:keep_chars].rsplit("\n", 1)[0] + "\n\n[...context trimmed to budget...]"
        est = max(1, len(out) // chars_per_token)
        trimmed = True
    return {"estimated_tokens": est, "trimmed": trimmed, "text": out, "chars": len(out)}


# ----------------------------------------------------------------------------
# Tool: schema_validator
# ----------------------------------------------------------------------------
def schema_validator(
    schema_name: str,
    instance: dict[str, Any],
    registry: Optional[Registry] = None,
    root: Optional[Path] = None,
    **_: Any,
) -> dict[str, Any]:
    """Validate an instance against a named schema (delegates to validators)."""
    from .validators import SchemaName, validate_instance
    from .config import Config
    try:
        name = SchemaName(schema_name)
    except ValueError as exc:
        return {"valid": False, "errors": [f"unknown schema: {schema_name}"]}
    if root is None and registry is not None:
        root = registry.root
    if root is None:
        return {"valid": False, "errors": ["no root available to load schema"]}
    return validate_instance(name, instance, Path(root))


# ----------------------------------------------------------------------------
# Tool: knowledge_grounding
# ----------------------------------------------------------------------------
def knowledge_grounding(
    registry: "Registry",
    advisor_id: str,
    max_papers: int = 6,
    **_: Any,
) -> dict[str, Any]:
    """Return the research papers that ground the given sub-advisor's domain.

    Enables citation traceability: the engine surfaces these as a ``citations``
    field and a "Research grounding" section in non-redirect responses.
    """
    papers = getattr(registry, "knowledge_base", []) or []
    selected = [pp for pp in papers if advisor_id in pp["applied_in"]["advisors"]]
    selected = selected[: int(max_papers)]
    return {
        "papers": [
            {
                "id": pp["id"],
                "citation": pp["citation"],
                "year": pp["year"],
                "type": pp["type"],
                "key_finding": pp["key_finding"],
                "grounding": pp["applied_in"]["grounding"],
            }
            for pp in selected
        ],
        "count": len(selected),
    }


# ----------------------------------------------------------------------------
# Handler resolution
# ----------------------------------------------------------------------------
_HANDLERS: dict[str, Callable[..., Any]] = {
    "tools.grounding_retrieval": grounding_retrieval,
    "tools.safety_gate": safety_gate,
    "tools.disclaimer_injector": disclaimer_injector,
    "tools.escalation_router": escalation_router,
    "tools.context_window_manager": context_window_manager,
    "tools.schema_validator": schema_validator,
    "tools.knowledge_grounding": knowledge_grounding,
}


def resolve_handler(dotted: str) -> Callable[..., Any]:
    """Resolve a dotted handler path (e.g. ``tools.safety_gate``)."""
    if dotted not in _HANDLERS:
        raise KeyError(f"Unknown tool handler: {dotted}")
    return _HANDLERS[dotted]


def available_tools() -> list[str]:
    return list(_HANDLERS.keys())