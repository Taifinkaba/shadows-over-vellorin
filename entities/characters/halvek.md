---
id: halvek
type: characters
status: canon
visibility: gm-reference
source_refs:
- entities/quests/open-quests.md
- archive/session-handoffs/year847-day472-user-handoff.txt
- changes/chronicles/character-reference-design-approval.md
---

# Halvek

Runesmith whom Theron has an outstanding objective to seek.


## Player-approved character reference design

Approved from the supplied character-sheet draft in [character-reference-design-approval](../../changes/chronicles/character-reference-design-approval.md). The appearance, clothing and mannerisms below are new reference design approved for repository use, not recovered historical observations. They do not establish a sighting, whereabouts, inventory acquisition, guilt, abilities, kinship or past action. Reference ages are design values, not a calendar advance; exact measurements not supplied below remain unspecified.

- **Recorded role and continuity:** Runesmith whom Theron has an outstanding objective to seek.
- **Sex, ancestry, age, measurements and appearance:** Dwarf male, reference-design age 112; 4 ft 7 in, 190 lb. Broad dense build, powerful hands. Copper-brown skin, dark amber eyes, heavy brows. Iron-gray hair tied back; thick beard in two short working braids.
- **Clothing and image-reference equipment:** Soot-darkened linen, heavy leather apron, reinforced boots, simple copper beard clasps; fine chisels and magnifying lens.
- **Personality, mannerisms and speech:** Exacting, reserved, interested in function. Turns objects toward light before judging; taps material with fingernail while considering it.
- **Historical gaps and boundaries:** Historical species/age were unspecified; dwarf and 112 are approved design. Location, specialties, reputation and prior Theron contact remain unknown.


## Character portrait

![Halvek — approved character reference portrait](../../artwork/character-references/halvek.png)

[Portrait gallery](../../artwork/character-references/README.md) · [Approved design provenance](../../changes/chronicles/character-reference-design-approval.md). Generated from the approved reference description; incidental visual details and background are artistic interpretation, not additional played facts.


## Character sheet

```yaml
character_sheet:
  id: halvek
  name: Halvek
  aliases: null
  ancestry: null
  sex: null
  age: null
  role: Runesmith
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
  recorded_context: Runesmith whom Theron has an outstanding objective to seek.
  specializations:
  - Runesmithing
  approved_portrait_reference:
    appearance: Dwarf male, reference-design age 112; 4 ft 7 in, 190 lb. Broad dense build, powerful hands.
      Copper-brown skin, dark amber eyes, heavy brows. Iron-gray hair tied back; thick beard in two short
      working braids.
    clothing: Soot-darkened linen, heavy leather apron, reinforced boots, simple copper beard clasps;
      fine chisels and magnifying lens.
    personality: Exacting, reserved, interested in function. Turns objects toward light before judging;
      taps material with fingernail while considering it.
    gaps: Historical species/age were unspecified; dwarf and 112 are approved design. Location, specialties,
      reputation and prior Theron contact remain unknown.
    artwork_ref: artwork/character-references/halvek.png
  source_refs:
  - entities/characters/halvek.md
  - changes/chronicles/character-reference-design-approval.md
  - changes/chronicles/vlcs-population-enrichment.md
  character_design_profile:
    classification: Prospective character design; use recorded facts wherever they exist
    apparent_age_for_art: 112 apparent design reference
    presentation_for_art: masculine-presenting
    visual_ancestry_or_form: humanoid
    appearance: Dwarf male, reference-design age 112; 4 ft 7 in, 190 lb. Broad dense build, powerful hands.
      Copper-brown skin, dark amber eyes, heavy brows. Iron-gray hair tied back; thick beard in two short
      working braids.
    wardrobe_and_props: Soot-darkened linen, heavy leather apron, reinforced boots, simple copper beard
      clasps; fine chisels and magnifying lens.
    character_motivation: Wants an inquiry grounded in artifacts and workmanship.
    practice_and_professional_skills:
    - runesmithing
    - tool preparation
    magic_and_healing: Ordinary nonmagical design. No personal spellcasting assigned.
    abilities_and_techniques:
    - 'Runesmithing: practical proficiency for roleplay and assessment.'
    unassessed_stat_proposal:
      hp_max: 24
      base_defense: 10
      str: 12
      dex: 11
      con: 12
      int: 12
      wis: 10
      cha: 10
      mp_max: 0
    portrait_reference: artwork/character-references/halvek.png
  image_generator_prompt: 'Full-body medieval high fantasy character portrait of Halvek, masculine-presenting,
    humanoid. Age presentation: 112 apparent design reference. Appearance: Dwarf male, reference-design
    age 112; 4 ft 7 in, 190 lb. Broad dense build, powerful hands. Copper-brown skin, dark amber eyes,
    heavy brows. Iron-gray hair tied back; thick beard in two short working braids. Clothing and posed
    props: Soot-darkened linen, heavy leather apron, reinforced boots, simple copper beard clasps; fine
    chisels and magnifying lens. Match the established face, build, colors and costume in artwork/character-references/halvek.png
    if supplied as a reference image. Three-quarter stance, unobstructed face and hands, even natural
    light, muted neutral backdrop, realistic fabric and material texture. Props are illustrative. No lettering,
    extra people, active spell effects, hidden symbols, or scene-specific location clues.'
  living_profile:
    schema_version: 1
    kind: humanoid
    sections:
      appearance:
        distinctive_features:
          value: Dwarf male, reference-design age 112; 4 ft 7 in, 190 lb. Broad dense build, powerful
            hands. Copper-brown skin, dark amber eyes, heavy brows. Iron-gray hair tied back; thick beard
            in two short working braids.
          evidence: player-approved-design
          source_refs: &id001
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/halvek.md
          scope: design-reference
          visibility: player_known
        height:
          value:
            value: 55
            unit: in
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        weight:
          value:
            value: 190
            unit: lb
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        eyes:
          value: dark amber eyes
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        hair:
          value: Iron-gray hair tied back
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        build:
          value: Broad dense build, powerful hands
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        skin:
          value: Copper-brown skin
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
      equipment:
        clothing:
          value: Soot-darkened linen, heavy leather apron, reinforced boots, simple copper beard clasps;
            fine chisels and magnifying lens.
          evidence: player-approved-design
          source_refs:
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/halvek.md
          scope: design-reference
          visibility: player_known
```
