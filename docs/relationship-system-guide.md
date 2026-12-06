# Vellorin Living Relationships System

Use the [registry](/entities/mechanics/relationship-registry.md) for a scene, the [GM workflow](relationship-gm-workflow.md) for adjudication, and the [data dictionary](relationship-data-dictionary.md) for approved bookkeeping. This system runs on existing campaign mechanics and the outside-world calendar.

| System | Mechanic or procedure |
|---|---|
| Core attributes | Familiarity measures acquaintance. Friendship measures personal fondness. Trust measures confidence in reliability. Respect measures regard. Romance measures romantic interest or aversion. Attraction measures personal attraction. Loyalty measures allegiance. Fear measures apprehension. |
| Asymmetry | An observer owns one directional assessment per perception. A reciprocal observation has its own evidence and values. |
| Perceived identities | Query the identity in the scene. An actual reveal requires discovery evidence and a reaction evaluation. Preserve separate impressions and never sum their scores. |
| Profiles | Four tracking levels support incidental encounters, recurring contacts, significant relationships, and major independent actors. Qualitative traits and approved design provenance stay distinct from recorded behavior. |
| Attraction | Record individual preferences only with evidence. Assess applicable adult sapient participants after maturity verification. Orientation comes from individual disclosure or approved characterization. Appearance stays with the individual character owner. |
| Compatibility | Compare individually evidenced preferences against known traits and field experiences in social, professional, adventuring or romantic domains. Use independent assessments with contributing evidence. |
| Formal statuses | Family, social, romance, professional, party, magical, companionship and hostile statuses coexist. Record terms, dates and acceptance where relevant. Calculated labels confer no oath, authority or consent. |
| First impressions | Store a sourced observation and optional score from −20 to +20. A later interaction has its own evidence. |
| Sentiments | Multiple memories may coexist. Temporary and fading sentiments can have explicit expiry. Persistent and event-bound memories can be resolved with evidence and retained in replay. |
| Dynamics | Track sourced dynamics by domain and perspective, including playful, supportive, reserved, competitive, strained and protective. They guide characterization. |
| Satisfaction | Optional directional domain estimates use 1–5, from very unsatisfied to very satisfied. Consider conduct, promises, support and disagreement. Adjudicate conversations and choices before recording a change of status. |
| Boundaries and agreements | Separate individual preferences, communicated boundaries, discussed intentions and mutually accepted obligations. Resolve an alleged breach in context. |
| Gifts, favors and promises | Reference transfers in economy and inventory authorities. Record responses, acceptance, outcomes and renegotiation in the relationship ledger. A missed deadline requests a review. |
| Rivalries and reconciliation | Record the basis of competition, hostility, retained respect, apologies and changed conduct. A reconciliation event preserves earlier evidence and can have zero numerical effect. |
| Family | Use confirmed lineage and guardianship authorities. Score affection and trust independently of kinship. |
| Companionship | Track handler confidence, comfort, training and companionship separately. Preserve autonomy and welfare. Magical bond values remain in the magical authority. |
| Group cohesion | Record actual coordination, confidence, morale, professional trust, social cohesion and conflict management. Use field evidence and faction-owned membership. |
| NPC autonomy | NPCs may initiate, decline, negotiate, compete, grieve or leave in authorized play. Account for location, travel, communication, resources and independent priorities. |
| Calendar | Use annual days 1–365 and exact outside-world times where known. Time by itself supplies no decay, breach, event, or emotion. |
| Ledger | Reviewed events replay deterministically from baselines. Corrections preserve the original and apply compensating changes. |
| GPT context | Fetch only scene participants, applicable public claims, recent history and commitments. Use the exact perceived identity. |
| Campaign UI | Use independently closed disclosure blocks in the existing narration interface. Filter knowledge before rendering. |
| Historical migration | Reproduce the evidence audit and sparse baselines. Unverified histories and scores remain unassessed. |
| Validation | Validate schemas, provenance, privacy, membership and event replay from repository validation and dedicated tests. |

## Numerical resolution

Signed fields run from −100 to 100. Familiarity, attraction and fear use 0–100. Null means unassessed. Zero records an assessed absence or neutral score. Non-applicability is independent of either. An explicit assessment event can initialize a score, with a reason and source. Use player authorization for player-owned feelings.

| Tier | Positive | Negative |
|---|---:|---:|
| Awful | 0.50 | 1.25 |
| Poor | 0.75 | 1.10 |
| Neutral | 1.00 | 1.00 |
| Good | 1.15 | 1.00 |
| Amazing | 1.25 | 1.00 |

Unknown compatibility uses a disclosed computational fallback of 1. Repeated, materially identical positive interactions use factors 1, 0.50, 0.25 and 0. Meaningfully different shared experiences can start a separate sequence. Serious betrayals and consequential breaches bypass discounts. Round the combined Decimal product to the nearest integer with ties away from zero, clamp once, and record the actual difference. Use relevant attributes only.

Ordinary pleasant dialogue or a meal can contribute 0–2, humor 1–3, a thoughtful gift 1–5, assistance or an important promise kept 3–8, rescue 8–15, and major accomplishment 5–12. Minor disagreement can contribute 0 to −2, insult −2 to −6, broken promise −5 to −15 and major betrayal −15 to −40. These ranges guide contextual outcomes. An interaction may leave all values unchanged.

**Synthetic example outside campaign canon.** A companion with assessed trust 99 experiences a meaningful first success worth +4. Good compatibility produces 4.6, rounded to 5. Trust clamps at 100 and the applied change is +1. Friendship, romance and loyalty receive no update. Repeating a routine favor can have no effect.
