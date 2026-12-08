---
id: corven
type: characters
status: last-verified
visibility: gm-reference
source_refs:
- archive/legacy-modules/codex/02-system-2-character-inventory-mechanics-ledger.md
- archive/legacy-modules/codex/10-v1-4-reconciliation-of-roster-routes-and-evidence-out-of-world.md
- archive/legacy-modules/codex/03-system-3-quests-consequences-faction-clocks.md
- archive/legacy-modules/codex/11-v1-5-final-cross-session-verification-audit-out-of-world-no-gamep.md
- archive/session-handoffs/year848-day124-user-handoff.txt
- changes/chronicles/character-reference-design-approval.md
---

# Corven

Adversary at large in last verified Day 44 record; no later defeat/capture established.

## Update — Year 848 Suncrest 4 Day 124, 01:45

A lodge supervisor also named Corven surrendered at North Return House. Identity with this older adversary is not established by the supplied handoff. See separate `corven-north-return-house` record; this historical adversary’s disposition remains unverified.


## Player-approved character reference design

Approved from the supplied character-sheet draft in [character-reference-design-approval](../../changes/chronicles/character-reference-design-approval.md). The appearance, clothing and mannerisms below are new reference design approved for repository use, not recovered historical observations. They do not establish a sighting, whereabouts, inventory acquisition, guilt, abilities, kinship or past action. Reference ages are design values, not a calendar advance; exact measurements not supplied below remain unspecified.

- **Recorded role and continuity:** Unresolved earlier adversary; last verified at large in Day44 record. Malrec/Corven thread remains unresolved for this individual.
- **Sex, ancestry, age, measurements and appearance:** Human male, 50; 5 ft 11 in, 170 lb. Thin upright build, cool beige skin, narrow face, deep-set brown eyes. Dark hair graying above ears; clean-shaven.
- **Clothing and image-reference equipment:** Restrained charcoal clothing, high-collared wool coat, worn gloves; no confirmed faction emblem.
- **Personality, mannerisms and speech:** Controlled, watchful, spare expression. Turns whole head toward speaker; allows silence before replying.
- **Historical gaps and boundaries:** Later whereabouts, exact activities and identity relative to North Return House Corven. Visual distinction does not resolve identity.


## Character portrait

![Corven — original adversary — approved character reference portrait](../../artwork/character-references/corven.png)

[Portrait gallery](../../artwork/character-references/README.md) · [Approved design provenance](../../changes/chronicles/character-reference-design-approval.md). Generated from the approved reference description; incidental visual details and background are artistic interpretation, not additional played facts.


## Character sheet

```yaml
character_sheet:
  id: corven
  name: Corven
  aliases: null
  ancestry: null
  sex: null
  age: null
  role: Earlier conspiracy adversary
  rank: null
  level: null
  hp: null
  hp_max: null
  mp: null
  mp_max: null
  defense: null
  equipped_defense: null
  str: null
  dex: null
  con: null
  int: null
  wis: null
  cha: null
  unspent_attributes: null
  skills: null
  abilities: null
  equipment: null
  mount: null
  personal_cash: null
  relationships: null
  assessment: null
  recorded_context: Adversary at large in last verified Day 44 record; no later defeat/capture established.
  approved_portrait_reference:
    appearance: Human male, 50; 5 ft 11 in, 170 lb. Thin upright build, cool beige skin, narrow face,
      deep-set brown eyes. Dark hair graying above ears; clean-shaven.
    clothing: Restrained charcoal clothing, high-collared wool coat, worn gloves; no confirmed faction
      emblem.
    personality: Controlled, watchful, spare expression. Turns whole head toward speaker; allows silence
      before replying.
    gaps: Later whereabouts, exact activities and identity relative to North Return House Corven. Visual
      distinction does not resolve identity.
    artwork_ref: artwork/character-references/corven.png
  source_refs:
  - entities/characters/corven.md
  - changes/chronicles/character-reference-design-approval.md
  - changes/chronicles/vlcs-population-enrichment.md
  character_design_profile:
    classification: Prospective character design; use recorded facts wherever they exist
    apparent_age_for_art: '39'
    presentation_for_art: masculine-presenting
    visual_ancestry_or_form: humanoid
    appearance: Human male, 50; 5 ft 11 in, 170 lb. Thin upright build, cool beige skin, narrow face,
      deep-set brown eyes. Dark hair graying above ears; clean-shaven.
    wardrobe_and_props: Restrained charcoal clothing, high-collared wool coat, worn gloves; no confirmed
      faction emblem.
    character_motivation: Wants room to make his own decisions.
    practice_and_professional_skills:
    - route awareness
    - cautious conversation
    magic_and_healing: Ordinary nonmagical design. No personal spellcasting assigned.
    abilities_and_techniques:
    - 'Route awareness: practical proficiency for roleplay and assessment.'
    unassessed_stat_proposal:
      hp_max: 18
      base_defense: 8
      str: 9
      dex: 10
      con: 10
      int: 10
      wis: 10
      cha: 10
      mp_max: 0
    portrait_reference: artwork/character-references/corven.png
  image_generator_prompt: 'Full-body medieval high fantasy character portrait of Corven, masculine-presenting,
    humanoid. Age presentation: 39. Appearance: Human male, 50; 5 ft 11 in, 170 lb. Thin upright build,
    cool beige skin, narrow face, deep-set brown eyes. Dark hair graying above ears; clean-shaven. Clothing
    and posed props: Restrained charcoal clothing, high-collared wool coat, worn gloves; no confirmed
    faction emblem. Match the established face, build, colors and costume in artwork/character-references/corven.png
    if supplied as a reference image. Three-quarter stance, unobstructed face and hands, even natural
    light, muted neutral backdrop, realistic fabric and material texture. Props are illustrative. No lettering,
    extra people, active spell effects, hidden symbols, or scene-specific location clues.'
  living_profile:
    schema_version: 1
    kind: humanoid
    sections:
      appearance:
        distinctive_features:
          value: Human male, 50; 5 ft 11 in, 170 lb. Thin upright build, cool beige skin, narrow face,
            deep-set brown eyes. Dark hair graying above ears; clean-shaven.
          evidence: player-approved-design
          source_refs: &id001
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/corven.md
          scope: design-reference
          visibility: player_known
        height:
          value:
            value: 71
            unit: in
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        weight:
          value:
            value: 170
            unit: lb
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        eyes:
          value: deep-set brown eyes
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        hair:
          value: Dark hair graying above ears
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        build:
          value: Thin upright build, cool beige skin, narrow face, deep-set brown eyes
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        skin:
          value: cool beige skin
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
      equipment:
        clothing:
          value: Restrained charcoal clothing, high-collared wool coat, worn gloves; no confirmed faction
            emblem.
          evidence: player-approved-design
          source_refs:
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/corven.md
          scope: design-reference
          visibility: player_known
```
