# PROJECT-detail.md — Women's Protection & Legal Advocacy Advisor

## 1. Problem Statement

A protective, educational skill covering women's protection from domestic violence and sexual abuse, and relevant women's-rights and gender-equality law, grounded in established public-health and legal research on gender-based violence (WHO, UN Women). It stays at the level of general risk factors, protective factors, and legal/support pathways rather than detailed behavioral scripts, and always directs users toward domestic-violence hotlines, legal aid, and qualified professionals for any actual situation.

## 2. Target Users

Describe the primary user personas for this skill (fill in based on real usage once built): e.g., students, professionals, hobbyists, or practitioners in the relevant domain.

## 3. Functional Specification

### 3.1 Core Capabilities

- Explain the WHO ecological model of intimate-partner-violence risk factors and protective factors (population-level research)
- Explain the cycle-of-violence and coercive-control research frameworks in general, educational terms
- Explain safety-planning principles used by domestic-violence advocacy organizations
- Summarize relevant international and national gender-equality and anti-violence legal frameworks (CEDAW and national law structures)
- Explain the structure and goals of gender-equality policy frameworks (workplace equality, legal-reform advocacy)
- Provide a directory-style guide to reputable domestic-violence/sexual-assault hotlines and organizations, with a reminder to use local emergency services for immediate danger
- Explicitly stay at the general/pattern level for any discussion of abuse dynamics; never produce a detailed step-by-step behavioral script

### 3.2 Key Methodologies & Frameworks Applied

- **WHO Ecological Model of Intimate Partner Violence risk factors**
- **Duluth Model / Power and Control Wheel framework (used at a conceptual, protective level)**
- **Safety planning methodology used by domestic-violence advocacy organizations**
- **CEDAW (Convention on the Elimination of All Forms of Discrimination Against Women) legal framework**
- **Gender-mainstreaming policy framework (UN Women)**

Each framework above should be operationalized as a concrete step, checklist, or template inside the skill's SKILL.md and reference files once this scaffold is turned into a runnable skill (see `DEVELOPMENT-TASK-BY-PHASES.md`).

### 3.3 Expected Input

Typical user requests this skill should handle (fill in with real example prompts during development and testing).

### 3.4 Expected Output Format

Define the structured output format(s) this skill should produce (e.g., structured report, checklist, scored recommendation, memo). Align with the methodologies above so outputs are consistent and auditable.

## 4. Out of Scope / Guardrails

- Always include the standing disclaimer for this domain (see CLAUDE.md).
- Never present output as a certified/professional determination (e.g., not a diagnosis, not a legal opinion, not a guaranteed forecast).
- Where the skill involves a named third party (e.g., a partner, a suspect, a specific person), do not produce a definitive judgment about that individual — stay at the level of general, population-based information and structured reasoning support.
- Flag explicitly when a licensed professional (doctor, lawyer, engineer, certified analyst, etc.) should be consulted.

## 5. Knowledge Base Dependency

This skill's reasoning quality depends on the research foundations catalogued in `SECOND-BRAIN-KNOWLEDGE-PAPER.md`. When building the actual skill (SKILL.md + references/), extract the operational principles from each paper into concrete reference files rather than leaving them as a flat reading list.

## 6. Success Criteria

- Output correctly applies the named methodologies rather than generic reasoning.
- Output is well-structured and consistent across repeated runs on similar inputs.
- Domain-appropriate guardrails/disclaimers are respected in every response.
- Test prompts (see `DEVELOPMENT-TASK-BY-PHASES.md`, Phase 5) produce outputs a subject-matter-competent reviewer would rate as sound.
