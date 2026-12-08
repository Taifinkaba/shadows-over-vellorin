# VLCS Phase III character design and completion

See [Phase IV canon adoption](character-canon-adoption.md) for subsequent field-level rulings.

The Phase III handoff authorizes prospective design work. The reviewed player directory reflects recovered evidence, including Theron's measurements, named DSI subjects, historical readings and creature form references. Proposed attire, measurement estimates, personal preferences, professional skills and techniques remain in the review packets. Campaign time remains at **Year 862 Day 117, 21:00, Hollow Exchange, Caelthorne. Session ENDED.**

## Review and approval

The [design packets](/state/characters/phase-iii-designs.json) are keyed by existing entity ID. Each packet points to its existing character authority, separates inherited proposed work from recovered evidence and lists prior portrait references. View the [artwork queue](/state/characters/phase-iii-artwork.json) by its priority field. Each prompt contains shot instructions. The artwork manifest still owns actual portraits and reservations.

| Batch | Design scope |
|---|---|
| A | Nine Crossroads member references, including Theron's underlying character |
| B | Ashvale family and original companions |
| C | Twenty-eight dragon overhaul packets, two wyverns and the shared form reference |
| D | Selected original allies and recurring companions |
| E | Named DSI students and instructors, with dated assessments where sourced |
| F | Copper Serpents, Hollow Exchange contacts and Greenhollow encounter figures |
| G | Thornroot household, specialist trades and regional commerce |
| H | Selected remaining named NPCs, including approved civilian design references |
| I | Selected animals, spirits, constructs and the Astral Leviathan |

For an individual approval, give the entity ID and the sections approved. For batch approval, give the batch letter, the IDs and section names covered, and any exclusions. A later implementation can reference that dated player ruling when transferring values to the existing owner. Approval of a portrait or attire cannot grant a technique, authorize a transformation, or transfer property.

Use `python scripts/character_context.py rhovan-ashfang --mode design-review --gm-local` to see a draft alongside its existing sheet. The explicit review mode includes pending artwork. Use ordinary context or the atlas People directory to retrieve the reviewed player-facing reference.

## Evidence and coverage

The [comparable metrics](/state/characters/phase-iii-metrics.json) retain the merged Phase II baseline. The [per-owner audit](/state/characters/completeness.json) carries proposed measurements separately from approved physical completeness. The approved thresholds remain the Phase II core fields. A prepared measurement list omitting a known garment reference does not overwrite that reference. Dimensions in the proposed tailoring and dragon model sheets are estimates for forward illustration only.

All 285 character and 104 creature records are included in the audit. Phase III adds source-backed fields to 17 character sheets and six creature references. The approved current combat and physical completeness counts remain six and 26 respectively. Three additional historical-combat profiles, three indexed social profiles and 18 new reviewed encyclopedia entries are available. Two wyverns now have their own form classification, maintaining the same applicable core field criteria. The 26 approved portraits and 42 existing artwork files are preserved.

The nine batches hold 133 review packets, including 49 creature and form records, 111 proposed personality references and 132 artwork prompts. The 17 Phase II draft decisions are retained inside their complete-packet reviews. Two Sylvara spell proposals and the 168 carried dragon techniques await individual mechanical approval. Those proposals neither certify the technique nor supply a scene where it was used.

Outstanding physical and current-combat fields are reported by owner and include figures the evidence cannot establish. This pass does not yet supply bespoke drafts for every named NPC or creature. It covers the priority roster and selected supporting owners. The academy's aggregate registration count does not supply people, identities or capabilities for unnamed participants.

The four audit flags remain open. The Varrick Hollowmere lead affects both Varric Dellen and Varric Dorne. Edrin Mossvale remains distinct from Edrin Mosswell until verified. Nyssara Duskveil's same-name warning requires chronology and identity evidence. Lady Vespara remains separate from Vespera Amberveil, and Harlan Wheatmere remains separate from Harlan Wicks. Source gaps for Theron's mother's personal identity, the three unavailable portraits and historical progression remain in the [verification queue](/state/open-verifications.md).
