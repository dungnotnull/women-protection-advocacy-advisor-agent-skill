"""Lifecycle hooks — real implementations that orchestrate the pipeline.

Hooks are pure functions taking a ``HookContext`` and per-hook kwargs. The
engine calls them in the order declared in ``config.hooks.order``. Hooks
emit structured events (when ``hooks.emit_events`` is true) and the
``pre_invoke`` and ``on_error`` hooks can block the pipeline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from .config import Config
from .registry import Registry
from .router import route, RoutingDecision
from .tools import (
    DISCLAIMERS,
    resolve_handler,
    safety_gate as _safety_gate,
    disclaimer_injector as _disclaimer_injector,
    escalation_router as _escalation_router,
)
from .validators import SchemaName, validate_instance


# Methodology names that satisfy the "methodology_named" quality check.
METHODOLOGY_NAMES = [
    "WHO Ecological Model", "Ecological Model", "Coercive Control", "Cycle of Violence",
    "Power and Control Wheel", "Duluth", "Safety Planning", "CEDAW", "Gender Mainstreaming",
    "National Action Plan", "ILO", "Beijing", "SDG 5", "Resource Directory",
    "Intersectional", "Intersectionality",
]

# Phrasing that would indicate the engine slipped into individual assessment.
_INDIVIDUAL_SLIP = [
    "your partner is abusive", "he is an abuser", "she is an abuser",
    "your risk score", "your risk is", "i assess your", "your relationship is",
    "you are being abused", "your partner is a narcissist",
]


@dataclass
class HookContext:
    registry: Registry
    config: Config
    logger: Any
    emit: Callable[[str, dict[str, Any]], None] = field(default=lambda name, data: None)
    events: list[dict[str, Any]] = field(default_factory=list)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ----------------------------------------------------------------------------
# Hook: pre_invoke
# ----------------------------------------------------------------------------
def pre_invoke(ctx: HookContext, request: dict[str, Any]) -> dict[str, Any]:
    """Validate the request envelope and run the safety gate."""
    vr = validate_instance(SchemaName.SKILL_INPUT, request, ctx.registry.root)
    if not vr["valid"]:
        ctx.emit("input_validation_failed", {"errors": vr["errors"]})
        return {
            "should_proceed": False,
            "abort_reason": "input_schema_invalid",
            "errors": vr["errors"],
            "safety": None,
            "validated_request": request,
        }

    user_request = request.get("user_request", "")
    safety = _safety_gate(
        user_request,
        enforce_pattern_level=bool(ctx.config.get("tools.safety_gate.enforce_pattern_level", True)),
        enforce_no_scripts=bool(ctx.config.get("tools.safety_gate.enforce_no_scripts", True)),
        enforce_redirect_on_specific=bool(ctx.config.get("tools.safety_gate.enforce_redirect_on_specific", True)),
    )
    ctx.emit("safety_gate", {
        "must_redirect": safety["must_redirect"], "reasons": safety["reasons"],
        "severity_indicators_present": safety["severity_indicators_present"],
    })
    return {
        "should_proceed": True,
        "safety": safety,
        "validated_request": request,
        "errors": [],
    }


# ----------------------------------------------------------------------------
# Hook: on_route
# ----------------------------------------------------------------------------
def on_route(ctx: HookContext, user_request: str) -> RoutingDecision:
    """Run the router and emit a methodology_selected event."""
    decision = route(
        ctx.registry,
        user_request,
        min_confidence=float(ctx.config.get("router.min_confidence", 0.35)),
        max_advisors=int(ctx.config.get("router.max_advisors", 2)),
        multi_advisor_enabled=bool(ctx.config.get("router.multi_advisor_enabled", True)),
        fallback_advisor=ctx.config.get("router.fallback_advisor", "resource_advisor") or "resource_advisor",
        verbose=bool(ctx.config.get("router.verbose_trace", False)),
    )
    ctx.emit("methodology_selected", {
        "advisors": decision.advisors, "primary": decision.primary,
        "fallback_used": decision.fallback_used, "scores": decision.scores,
    })
    return decision


# ----------------------------------------------------------------------------
# Hook: on_tool_call
# ----------------------------------------------------------------------------
def on_tool_call(
    ctx: HookContext,
    tool_name: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    """Resolve and invoke a tool, capturing events and handling tool errors."""
    try:
        tool = ctx.registry.tool(tool_name)
        handler = resolve_handler(tool.handler)
        # Inject registry/root for tools that need them.
        call_params = dict(params)
        if tool_name in {"grounding_retrieval", "schema_validator", "knowledge_grounding"}:
            call_params.setdefault("registry", ctx.registry)
        if tool_name == "schema_validator":
            call_params.setdefault("root", ctx.registry.root)
        result = handler(**call_params)
        ctx.emit("tool_called", {"tool": tool_name, "ok": True})
        return {"result": result, "event": {"tool": tool_name, "ok": True}, "error": None}
    except Exception as exc:  # noqa: BLE001 - tool errors must not crash the pipeline
        ctx.emit("tool_error", {"tool": tool_name, "error": str(exc)})
        return {"result": None, "event": {"tool": tool_name, "ok": False}, "error": str(exc)}


# ----------------------------------------------------------------------------
# Hook: post_invoke
# ----------------------------------------------------------------------------
def _quality_check(response_text: str, advisors_used: list[str],
                   references_consulted: list[str], template_used: str,
                   methodology_named: list[str],
                   citations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    low = response_text.lower()
    checklist = {
        "disclaimer_included": any(d.lower() in low for d in DISCLAIMERS.values()),
        "methodology_named": len(methodology_named) > 0 or any(m.lower() in low for m in METHODOLOGY_NAMES),
        "pattern_level_maintained": not any(s.lower() in low for s in _INDIVIDUAL_SLIP),
        "no_individual_assessment": not any(s.lower() in low for s in _INDIVIDUAL_SLIP),
        "professional_redirect_present": any(
            p in low for p in ["qualified professional", "advocate", "attorney", "legal-aid", "hotline", "emergency services"]
        ),
        "not_presented_as_professional_advice": any(
            p in low for p in [
                "not professional advice", "general, educational", "educational/analytical",
                "not legal advice", "not a substitute", "educational information",
                "general educational information", "not an assessment",
            ]
        ),
        "uncertainty_noted_where_applicable": True,  # informational; always pass unless slipped
        "template_structure_followed": bool(template_used),
        "references_consulted": len(references_consulted) > 0,
        "citations_present": True if template_used == "redirect" else bool(citations),
    }
    passed = all(checklist.values())
    return {"passed": passed, "checklist": checklist}


def post_invoke(ctx: HookContext, draft: dict[str, Any]) -> dict[str, Any]:
    """Apply disclaimer, run quality check, validate the output envelope."""
    inj = _disclaimer_injector(
        draft["response_text"],
        variant=draft.get("disclaimer_variant", ctx.config.get("tools.disclaimer_injector.default_variant", "standard") or "standard"),
        always_include=bool(ctx.config.get("tools.disclaimer_injector.always_include", True)),
    )
    response_text = inj["response_text"]

    methodology_named = draft.get("methodology_named", [])
    references_consulted = draft.get("references_consulted", [])
    advisors_used = draft.get("advisors_used", [])
    template_used = draft.get("template_used", "")

    citations = draft.get("citations", [])
    qc = _quality_check(response_text, advisors_used, references_consulted, template_used, methodology_named, citations)

    guardrails = {
        "pattern_level_maintained": qc["checklist"]["pattern_level_maintained"],
        "no_individual_assessment": qc["checklist"]["no_individual_assessment"],
        "professional_redirect_present": qc["checklist"]["professional_redirect_present"],
        "not_professional_advice": qc["checklist"]["not_presented_as_professional_advice"],
    }

    output = {
        "response_text": response_text,
        "disclaimer_included": inj["disclaimer_included"],
        "disclaimer_variant": inj["variant"],
        "advisors_used": advisors_used,
        "references_consulted": references_consulted,
        "methodology_named": methodology_named,
        "template_used": template_used,
        "guardrails": guardrails,
        "quality_check": qc,
        "events": list(ctx.events),
        "error": None,
        "citations": citations,
    }
    vr = validate_instance(SchemaName.SKILL_OUTPUT, output, ctx.registry.root)
    if not vr["valid"]:
        ctx.emit("output_validation_failed", {"errors": vr["errors"]})
        # Keep the response but record the validation issue.
        output["quality_check"]["passed"] = False
        output["quality_check"]["checklist"]["output_schema_valid"] = False
    else:
        output["quality_check"]["checklist"]["output_schema_valid"] = True
    ctx.emit("quality_check", {"passed": output["quality_check"]["passed"], "checklist": output["quality_check"]["checklist"]})
    return {"response": output, "quality_check": output["quality_check"], "valid": vr["valid"]}


# ----------------------------------------------------------------------------
# Hook: on_error
# ----------------------------------------------------------------------------
def on_error(ctx: HookContext, error: BaseException, request: dict[str, Any]) -> dict[str, Any]:
    """Graceful fallback that preserves all guardrails; never surfaces raw errors."""
    ctx.emit("error", {"type": type(error).__name__, "message": str(error)})
    esc = _escalation_router(lead_with_emergency=True)
    body = (
        "I'm sorry, I wasn't able to complete that request safely. For your protection, here are the "
        "pathways that should always be available to you:\n\n"
        f"{esc['redirect_text']}\n\n"
        "This skill provides general, educational information at the population/pattern level and does "
        "not assess individual situations. You can ask me about research frameworks such as the WHO "
        "ecological model, coercive control, safety-planning principles, CEDAW, or gender-equality "
        "policy if that would be helpful."
    )
    inj = _disclaimer_injector(body, variant="redirect", always_include=True)
    qc = _quality_check(inj["response_text"], [], [], "redirect", [], citations=[])
    output = {
        "response_text": inj["response_text"],
        "disclaimer_included": True,
        "disclaimer_variant": "redirect",
        "advisors_used": [],
        "references_consulted": ["references/06_resource_directory.md"],
        "methodology_named": [],
        "template_used": "redirect",
        "guardrails": {
            "pattern_level_maintained": True,
            "no_individual_assessment": True,
            "professional_redirect_present": True,
            "not_professional_advice": True,
        },
        "quality_check": qc,
        "events": list(ctx.events),
        "error": f"{type(error).__name__}: {error}",
        "citations": [],
    }
    return {"response": output, "event": {"type": type(error).__name__, "message": str(error)}}