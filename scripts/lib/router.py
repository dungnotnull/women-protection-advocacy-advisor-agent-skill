"""Chain-of-thought router.

Scores every registered sub-advisor against the user request using a
deterministic, transparent keyword-overlap + weight model, then selects
the best one(s). "Chain-of-thought" here means the scoring rationale is
fully explicit and emitted as an event so routing is auditable.

This is deliberately non-LLM: it is reproducible, testable, and cheap.
The engine could be extended to an LLM router by swapping ``route`` to
call an external classifier while keeping the same return contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .registry import Registry, SubAdvisor


@dataclass
class RoutingDecision:
    advisors: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    rationale: dict[str, Any] = field(default_factory=dict)
    fallback_used: bool = False
    primary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "advisors": self.advisors,
            "scores": self.scores,
            "rationale": self.rationale,
            "fallback_used": self.fallback_used,
            "primary": self.primary,
        }


def _score_advisor(adv: SubAdvisor, request_lower: str) -> tuple[float, dict[str, Any]]:
    hits: list[str] = []
    score = 0.0
    for kw in adv.intent_keywords:
        if kw in request_lower:
            score += 1.0
            hits.append(kw)
    for kw in adv.negative_keywords:
        if kw in request_lower:
            score -= 0.5  # mild penalty; does not exclude
            hits.append(f"-{kw}")
    weighted = score * adv.weight
    return weighted, {
        "keyword_hits": hits,
        "raw_score": score,
        "weight": adv.weight,
        "weighted_score": weighted,
    }


def route(
    registry: Registry,
    user_request: str,
    min_confidence: float = 0.35,
    max_advisors: int = 2,
    multi_advisor_enabled: bool = True,
    fallback_advisor: str = "resource_advisor",
    verbose: bool = False,
) -> RoutingDecision:
    """Return a routing decision for the request."""
    request_lower = user_request.lower()
    scored: list[tuple[str, float, dict[str, Any]]] = []
    for sid, adv in registry.sub_advisors.items():
        w, info = _score_advisor(adv, request_lower)
        scored.append((sid, w, info))
    scored.sort(key=lambda x: x[1], reverse=True)
    scores = {sid: round(w, 3) for sid, w, _ in scored}
    rationale = {sid: info for sid, _, info in scored}

    top = scored[0] if scored else None
    chosen: list[str] = []
    fallback = False
    primary = ""

    if top is None or top[1] < min_confidence:
        chosen = [fallback_advisor] if fallback_advisor in registry.sub_advisors else []
        fallback = True
        primary = chosen[0] if chosen else ""
    else:
        primary = top[0]
        chosen = [primary]
        if multi_advisor_enabled and max_advisors > 1:
            for sid, w, _ in scored[1:]:
                if len(chosen) >= max_advisors:
                    break
                if w >= min_confidence and sid not in chosen:
                    chosen.append(sid)

    decision = RoutingDecision(
        advisors=chosen, scores=scores, rationale=rationale,
        fallback_used=fallback, primary=primary,
    )
    if verbose:
        decision.rationale["_verbose"] = {
            "min_confidence": min_confidence, "max_advisors": max_advisors,
            "multi_advisor_enabled": multi_advisor_enabled,
        }
    return decision