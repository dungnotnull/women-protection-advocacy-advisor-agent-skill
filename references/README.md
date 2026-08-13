# references/ — Domain Knowledge & RAG Grounding Files

This directory holds the operationalized research foundations for the **Women's Protection & Legal Advocacy Advisor** skill. Each file distills principles from `SECOND-BRAIN-KNOWLEDGE-PAPER.md` into concrete, reusable grounding content that sub-advisors load on demand (progressive disclosure) rather than all at once.

## Files

| File | Domain | Owning sub-advisor | Source foundations |
|---|---|---|---|
| `01_who_ecological_model.md` | Risk & protective factors | `risk_factor_advisor` | WHO 2012; Heise 1998 |
| `02_cycle_of_violence_coercive_control.md` | Abuse-dynamics frameworks (conceptual) | `coercive_control_advisor` | Pence & Paymar 1993; Stark 2007; Bancroft 2002; Campbell 2003 |
| `03_safety_planning_principles.md` | Safety-planning methodology | `safety_planning_advisor` | Dutton 1992; NDVH; UN Women/WHO 2015 |
| `04_cedaw_and_legal_frameworks.md` | Legal structures | `legal_framework_advisor` | CEDAW 1979; World Bank 2019; ILO C.190 2019 |
| `05_gender_equality_policy.md` | Policy & advocacy structures | `policy_advisor` | UN Women 2021; UN Women mainstreaming; ILO C.190 |
| `06_resource_directory.md` | Hotlines & support pathways | `resource_advisor` | NDVH; NSVRC; UN Women 2020 |
| `07_intersectionality_and_protective_factors.md` | Cross-cutting protective synthesis | `risk_factor_advisor` + `policy_advisor` | Sokoloff & Dupont 2005; WHO 2021 |
| `08_glossary.md` | Terminology | all sub-advisors | aggregated |

## Authoring Discipline

- **Population/pattern level only** — never individual assessment or behavioral scripts.
- **Source-tagged** — each file names its research foundation.
- **Operational use section** — every file ends with explicit instructions for how the owning sub-advisor applies it.
- **Quick-reference summary table** — enables token-efficient grounding.
- **Cross-links** — files reference siblings so the router can chain grounding across sub-advisors.

## Loading

References are loaded by the `grounding_retrieval` tool via the registry map (`assets/registry/skill_registry.json`). See `../SKILL.md` and `../hooks/hooks_and_tools.md`.
