# RESEARCH-PAPER-KNOWLEDGE-BRAIN.md — Women's Protection & Legal Advocacy Advisor

A curated, applied research knowledge base of **26 authoritative sources** (peer-reviewed studies,
WHO/UN systematic reports, international legal instruments, and foundational books) underpinning this
skill. Unlike a flat reading list, each entry is mapped to the specific reference file, sub-advisor,
and concrete claim it grounds — so the skill's outputs are traceable to evidence (citation
traceability), improving accuracy and persuasiveness while staying at the population/pattern level.

> **Sourcing note:** These are well-established, widely-cited works in the gender-based-violence
> field. Citations (titles, years, venues) reflect standard scholarly references; before relying on a
> specific citation in a formal deliverable, verify the exact bibliographic details against a live
> database. Population-level findings are summarized; individual studies vary in design and context.

The machine-readable companion (`assets/registry/knowledge_base.json`) is loaded by the engine and
surfaced as a `citations` field in every non-redirect `SkillResponse`, and as a "Research grounding"
section in the response text.

---

## A. Ecological Model & Risk/Protective Factors (risk_factor_advisor → references/01, 07)

### 1. Heise, L. (1998). Violence Against Women: An Integrated, Ecological Framework. *Violence Against Women*, 4(3).
- **Type:** Peer-reviewed theoretical framework.
- **Key finding:** IPV is best understood as the product of factors at four interacting levels — individual, relationship, community, and societal — not any single cause.
- **Methodology:** Integration of empirical literature across disciplines into a multi-level ecological model.
- **Applied in:** `references/01_who_ecological_model.md` → `risk_factor_advisor` → grounds the four-level structure and the interaction principle of the ecological model.

### 2. World Health Organization (2012). *Understanding and Addressing Violence Against Women: Intimate Partner Violence.* WHO.
- **Type:** WHO information/technical brief.
- **Key finding:** Operationalizes the ecological model for IPV; documents population-level risk and protective factors and the public-health burden of IPV.
- **Methodology:** Synthesis of WHO evidence and population surveys.
- **Applied in:** `references/01_who_ecological_model.md` → `risk_factor_advisor` → grounds the per-level risk/protective factor lists and the public-health framing.

### 3. Abramsky, T., Watts, C. H., Garcia-Moreno, C., et al. (2011). What factors are associated with recent intimate partner violence? *BMC Medicine*, 9:117.
- **Type:** Peer-reviewed multi-country analysis.
- **Key finding:** Across 10 countries, factors such as partner controlling behavior, alcohol misuse, prior exposure to violence, and community tolerance were independently associated with recent IPV — empirical support for the ecological model.
- **Methodology:** Pooled analysis of the WHO Multi-Country Study on Women's Health and Domestic Violence (cross-sectional, multi-site).
- **Applied in:** `references/01_who_ecological_model.md` → `risk_factor_advisor` → grounds the empirical association of relationship- and community-level risk factors.

### 4. Heise, L., & Kotsadam, A. (2015). Cross-national and multilevel correlates of partner violence: an analysis of data from population-based surveys. *Social Science & Medicine*, 130.
- **Type:** Peer-reviewed cross-national study.
- **Key finding:** Gender inequality at the country level (e.g., gender gaps in education, employment) is associated with higher IPV prevalence, supporting societal-level factors in the ecological model.
- **Methodology:** Multilevel regression of Demographic and Health Survey (DHS) data across multiple countries.
- **Applied in:** `references/01_who_ecological_model.md` + `references/05_gender_equality_policy.md` → `risk_factor_advisor`/`policy_advisor` → grounds the societal-level gender-inequality risk factor and the policy link.

### 5. Jewkes, R. (2002). Intimate partner violence: causes and prevention. *The Lancet*, 359(9315).
- **Type:** Peer-reviewed review (Lancet VAW series).
- **Key finding:** IPV is preventable through multi-level interventions addressing gender inequality, poverty, and norms — prevention must be ecological and structural, not only individual.
- **Methodology:** Narrative evidence review.
- **Applied in:** `references/01_who_ecological_model.md` + `references/05_gender_equality_policy.md` → grounds the prevention-is-multi-level principle.

## B. Prevalence & Global Burden (risk_factor_advisor / resource_advisor → references/01, 06)

### 6. World Health Organization (2021). *Violence Against Women Prevalence Estimates, 2018.* WHO.
- **Type:** WHO global estimates.
- **Key finding:** ~1 in 3 ever-partnered women experience lifetime physical and/or sexual IPV; ~1 in 4 in the prior 12 months — establishing the scale that justifies service provision.
- **Methodology:** Pooled analysis of population surveys with modeling for missing data.
- **Applied in:** `references/01_who_ecological_model.md` + `references/06_resource_directory.md` → grounds prevalence framing and the service-need rationale.

### 7. Devries, K. M., Mak, J. Y., Bacchus, L. J., et al. (2013). The global prevalence of intimate partner violence against women. *Science*, 340(6140).
- **Type:** Peer-reviewed systematic review.
- **Key finding:** Global lifetime and past-year IPV prevalence estimates with regional variation; reinforces IPV as a leading population health problem.
- **Methodology:** Systematic review and meta-analysis of population-based studies.
- **Applied in:** `references/01_who_ecological_model.md` → grounds the global-burden and regional-variation claims.

### 8. Garcia-Moreno, C., Jansen, H. A. F. M., Ellsberg, M., Heise, L., Watts, C. (2006). Prevalence of intimate partner violence: findings from the WHO multi-country study on women's health and domestic violence. *The Lancet*, 368.
- **Type:** Peer-reviewed multi-country study.
- **Key finding:** Substantial variation in IPV prevalence across sites; high rates of severe injury and emotional abuse; partner control strongly associated with violence.
- **Methodology:** Standardized cross-sectional household survey in 10 countries.
- **Applied in:** `references/01_who_ecological_model.md` + `references/02_cycle_of_violence_coercive_control.md` → grounds the relationship-level control-vioassociation and severity findings.

## C. Health Consequences (safety_planning_advisor → references/03)

### 9. Campbell, J. C. (2002). Health consequences of intimate partner violence. *The Lancet*, 359(9314).
- **Type:** Peer-reviewed review (Lancet VAW series).
- **Key finding:** IPV causes acute and chronic physical and mental-health harm (injury, chronic pain, depression, PTSD, reproductive-health consequences), informing protective-factor and service design.
- **Methodology:** Evidence synthesis.
- **Applied in:** `references/03_safety_planning_principles.md` → `safety_planning_advisor` → grounds the health-impact rationale for early help-seeking and advocacy support.

### 10. Ellsberg, M., Jansen, H. A., Heise, L., Watts, C. H., Garcia-Moreno, C. (2008). Intimate partner violence and women's physical and mental health in the WHO multi-country study on women's health and domestic violence. *The Lancet*, 371.
- **Type:** Peer-reviewed multi-country study.
- **Key finding:** Strong, dose-response association between IPV severity and poor physical/mental health; emotional abuse independently harms health.
- **Methodology:** Cross-sectional analysis of the WHO multi-country dataset.
- **Applied in:** `references/03_safety_planning_principles.md` + `references/02_cycle_of_violence_coercive_control.md` → grounds the severity–harm relationship supporting professional risk awareness.

## D. Coercive Control & Abuse Dynamics (coercive_control_advisor → references/02)

### 11. Stark, E. (2007). *Coercive Control: How Men Entrap Women in Personal Life.* Oxford University Press.
- **Type:** Foundational scholarly book.
- **Key finding:** Reframes much abuse as a "liberty crime" — ongoing intimidation, isolation, degradation, and microregulation — often severe without frequent physical violence; "no hitting ≠ no abuse."
- **Methodology:** Theoretical synthesis + case analysis from legal/advocacy records.
- **Applied in:** `references/02_cycle_of_violence_coercive_control.md` → `coercive_control_advisor` → grounds the coercive-control framework and the entrapment-without-frequent-violence point.

### 12. Johnson, M. P. (1995/2008). A Typology of Domestic Violence: Intimate Terrorism, Violent Resistance, and Situational Couple Violence. *Journal of Marriage and Family* / Northeastern University Press.
- **Type:** Peer-reviewed typology/book.
- **Key finding:** Distinguishes "intimate terrorism" (coercive control-driven) from "situational couple violence" — explaining why patterns and risks differ, and why control-based abuse is the higher-lethality type.
- **Methodology:** Theoretical typology grounded in survey and clinical data.
- **Applied in:** `references/02_cycle_of_violence_coercive_control.md` → `coercive_control_advisor` → grounds the distinction between control-driven and situational violence and lethality implications.

### 13. Pence, E., & Paymar, M. (1993). *Education Groups for Men Who Batter: The Duluth Model.* Springer.
- **Type:** Foundational program/curriculum book.
- **Key finding:** The Power and Control Wheel organizes abusive tactics around a central dynamic of power and control, with physical/sexual violence as the enforcing rim — a conceptual map of abuse dimensions.
- **Methodology:** Curriculum development from survivor interviews and court-mandated program practice.
- **Applied in:** `references/02_cycle_of_violence_coercive_control.md` → `coercive_control_advisor` → grounds the Power and Control Wheel as a conceptual map (used educationally, not as a script).

### 14. Walker, L. E. (1979/1984). *The Battered Woman* / *The Battered Woman Syndrome.* Springer/Harper & Row.
- **Type:** Foundational scholarly book.
- **Key finding:** Describes the recurring "cycle of violence" (tension-building → acute incident → reconciliation/honeymoon → calm) as a commonly observed pattern — descriptive, not universal or predictive.
- **Methodology:** Clinical observation and qualitative interviews.
- **Applied in:** `references/02_cycle_of_violence_coercive_control.md` → `coercive_control_advisor` → grounds the cycle-of-violence phases and the "why leaving is not a single decision" insight.

### 15. Bancroft, L. (2002). *Why Does He Do That? Inside the Minds of Angry and Controlling Men.* Berkley Books.
- **Type:** Widely cited protective-education book.
- **Key finding:** Abusers' thinking patterns (entitlement, justifications, distortions) sustain coercive control; understanding these patterns supports survivor safety and reduces self-blame.
- **Methodology:** Clinical/practice synthesis from batterer intervention work.
- **Applied in:** `references/02_cycle_of_violence_coercive_control.md` → `coercive_control_advisor` → grounds the entitlement/justification framing at an educational level.

## E. Safety Planning, Risk Assessment & Intervention (safety_planning_advisor → references/03)

### 16. Dutton, M. A. (1992). *Empowering and Healing the Battered Woman: A Model for Assessment and Intervention.* Springer.
- **Type:** Foundational clinical/practice book.
- **Key finding:** Empowerment-based, person-centered safety planning and assessment — the person at risk leads, and intervention builds on their agency and context.
- **Methodology:** Clinical model development from shelter/advocacy practice.
- **Applied in:** `references/03_safety_planning_principles.md` → `safety_planning_advisor` → grounds the person-leads, empowerment-based safety-planning principles.

### 17. Campbell, J. C., Webster, D. W., et al. (2003). Risk factors for femicide in abusive relationships. *American Journal of Public Health*, 93(7).
- **Type:** Peer-reviewed case-control study.
- **Key finding:** Identifies population-level femicide-risk indicators (e.g., strangulation history, threats to kill, weapon access, escalating violence, pending separation, abuser's stepchild in home) — the empirical basis for the Danger Assessment.
- **Methodology:** Multisite case-control study comparing femicide with non-fatal abuse cases.
- **Applied in:** `references/03_safety_planning_principles.md` + `references/02_cycle_of_violence_coercive_control.md` → grounds the severity-indicator list and the "seek validated professional risk assessment" stance.

### 18. Gondolf, E. W. (2002). *Batterer Intervention Systems: Issues, Outcomes, and Recommendations.* Sage.
- **Type:** Scholarly book / program evaluation.
- **Key finding:** Effective response requires a coordinated intervention *system* (courts, programs, advocacy, services), not just a standalone batterer program — informing legal/support-pathway education.
- **Methodology:** Multi-site evaluation of batterer intervention systems.
- **Applied in:** `references/03_safety_planning_principles.md` + `references/05_gender_equality_policy.md` → grounds the multi-sector response principle.

### 19. Sanz-Barbero, B., Vives-Cases, C., et al. (2019). Intimate partner violence against young women: prevalence and associated factors in Europe. *BMC Public Health*, 19.
- **Type:** Peer-reviewed population study.
- **Key finding:** Young women show elevated IPV; associated factors include prior victimization and controlling partner behavior — population-level risk-pattern evidence for a specific age group.
- **Methodology:** Cross-sectional European survey analysis.
- **Applied in:** `references/01_who_ecological_model.md` + `references/07_intersectionality_and_protective_factors.md` → grounds age as an individual-level risk factor and population-pattern framing.

## F. Legal & Rights Frameworks (legal_framework_advisor → references/04)

### 20. UN General Assembly (1979). *Convention on the Elimination of All Forms of Discrimination Against Women (CEDAW).*
- **Type:** Binding international treaty.
- **Key finding:** States undertake to eliminate discrimination against women across political, economic, social, cultural, and civil life (Articles 1–16) — the international bill of rights for women.
- **Methodology:** Multilateral treaty drafting/ratification.
- **Applied in:** `references/04_cedaw_and_legal_frameworks.md` → `legal_framework_advisor` → grounds the international legal structure (definition of discrimination, Articles 2, 7–16, monitoring).

### 21. CEDAW Committee (1992 / 2017). *General Recommendation No. 19* and *General Recommendation No. 35* on gender-based violence against women.
- **Type:** Treaty-body interpretive guidance.
- **Key finding:** GBV against women is a form of discrimination prohibited by CEDAW; states have due-diligence obligations to prevent, investigate, punish, and provide reparation.
- **Methodology:** Interpretive recommendations by the treaty body.
- **Applied in:** `references/04_cedaw_and_legal_frameworks.md` → `legal_framework_advisor` → grounds the GBV-as-discrimination interpretation and state due-diligence obligations.

### 22. World Bank (2019). *Gender-Based Violence: A Cross-Cutting Legal and Policy Framework.* World Bank Group.
- **Type:** Applied comparative legal/policy report.
- **Key finding:** Effective protection depends on implementation and enforcement of criminal, civil (protection orders), family, and procedural law — gaps between law-on-the-books and law-in-practice are common and are an advocacy target.
- **Methodology:** Comparative legal/policy analysis across jurisdictions.
- **Applied in:** `references/04_cedaw_and_legal_frameworks.md` + `references/05_gender_equality_policy.md` → grounds the national legal-structure components and the enforcement-gap point.

### 23. International Labour Organization (2019). *Violence and Harassment Convention, 2019 (No. 190).*
- **Type:** Binding international labour standard.
- **Key finding:** Establishes the right to a world of work free from violence and harassment, including gender-based violence; requires prevention, protection, and enforcement — the workplace-equality legal anchor.
- **Methodology:** Tripartite standard-setting (governments, employers, workers).
- **Applied in:** `references/04_cedaw_and_legal_frameworks.md` + `references/05_gender_equality_policy.md` → grounds the workplace anti-harassment legal framework.

## G. Policy & Advocacy Frameworks (policy_advisor → references/05, 07)

### 24. UN Women (2021). *Handbook for National Action Plans on Violence Against Women.* UN Women.
- **Type:** Applied policy handbook.
- **Key finding:** Effective NAPs combine situational analysis, multi-sector coordination, prevention/protection/prosecution pillars, M&E, and a *costed budget*; common failure modes are unfunded plans and siloed coordination.
- **Methodology:** Policy guidance synthesizing country experience.
- **Applied in:** `references/05_gender_equality_policy.md` → `policy_advisor` → grounds the NAP component structure and failure modes.

### 25. UN Women (2020). *Facts and Figures: Ending Violence Against Women.* UN Women.
- **Type:** Evidence summary.
- **Key finding:** Consolidated prevalence, cost, and service-access evidence supporting the policy and service-provision case.
- **Methodology:** Aggregation of UN/WHO and academic evidence.
- **Applied in:** `references/05_gender_equality_policy.md` + `references/06_resource_directory.md` → grounds the evidence base for anti-violence strategy and service provision.

## H. Intersectionality & Survivor-Centered Practice (risk_factor_advisor / policy_advisor / resource_advisor → references/07, 06)

### 26. Sokoloff, N. J., & Dupont, I. (2005). Domestic violence at the intersections of race, class, and gender. *Violence Against Women*, 11(11).
- **Type:** Peer-reviewed theoretical/empirical article.
- **Key finding:** Single-axis (gender-only) analysis understates risk for the most marginalized groups; race, class, immigration status, sexuality, and disability compound risk and shape service access — protection must be intersectional and survivor-centered.
- **Methodology:** Intersectional theoretical analysis integrating empirical and community-based evidence.
- **Applied in:** `references/07_intersectionality_and_protective_factors.md` + `references/06_resource_directory.md` → grounds the intersectional framing, survivor-centered/autonomy-respecting principle, and specialized-resource rationale.

---

## How these papers are applied (operationalization)

1. **Per-reference grounding:** each reference file's "Source foundation" line names the papers it draws on; the corresponding sections operationalize their findings into concrete, pattern-level guidance (never into individual-case scripts).
2. **Citation traceability (engine):** `assets/registry/knowledge_base.json` maps each paper to its reference(s), sub-advisor(s), and the specific claim it grounds. The `knowledge_grounding` tool selects the supporting papers for the routed sub-advisor(s), and the engine emits a `citations` field plus a "Research grounding" section in every non-redirect response — so claims are auditable to evidence.
3. **Persuasion via evidence:** responses name both the *framework* (e.g., "WHO ecological model") and the *supporting research* (e.g., Heise 1998; Abramsky et al. 2011; Heise & Kotsadam 2015), increasing credibility while remaining general and educational.
4. **Boundaries preserved:** population-level findings are summarized; no paper is used to assess or label a specific individual. Where evidence is mixed or context-dependent, the skill says so.

## Companion to SECOND-BRAIN-KNOWLEDGE-PAPER.md

`SECOND-BRAIN-KNOWLEDGE-PAPER.md` is the original curated reading list (20 sources). This file
restructures and expands that base into 26 applied entries with explicit grounding mappings and adds
the machine-readable `knowledge_base.json` used by the runtime engine.