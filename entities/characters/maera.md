---
id: maera
type: characters
status: canon
visibility: gm-reference
source_refs:
- archive/session-handoffs/year847-day153-user-handoff.txt
- changes/chronicles/character-reference-design-approval.md
---

# Maera

Guardian of academy minor Mira Thorne; assists the pilot school. No surname or other relationship supplied.


## Player-approved character reference design

Approved from the supplied character-sheet draft in [character-reference-design-approval](../../changes/chronicles/character-reference-design-approval.md). The appearance, clothing and mannerisms below are new reference design approved for repository use, not recovered historical observations. They do not establish a sighting, whereabouts, inventory acquisition, guilt, abilities, kinship or past action. Reference ages are design values, not a calendar advance; exact measurements not supplied below remain unspecified.

- **Recorded role and continuity:** Guardian of Mira Thorne; assists academy pilot school.
- **Sex, ancestry, age, measurements and appearance:** Human female, 38; 5 ft 6 in, 165 lb. Solid, comfortably rounded build. Olive-brown skin, oval face, gray-green eyes. Dark brown hair in low braided bun, silver strands at temples.
- **Clothing and image-reference equipment:** Russet dress, cream sleeves, practical apron; dark shawl with plain bronze pin.
- **Personality, mannerisms and speech:** Warm, composed, protective without overbearing behavior. Straightens objects while thinking, meets children at eye level; becomes very still when a boundary is crossed.
- **Historical gaps and boundaries:** Surname, previous occupation and whether Mira's relative or another appointed guardian.


## Character portrait

![Maera — approved character reference portrait](../../artwork/character-references/maera.png)

[Portrait gallery](../../artwork/character-references/README.md) · [Approved design provenance](../../changes/chronicles/character-reference-design-approval.md). Generated from the approved reference description; incidental visual details and background are artistic interpretation, not additional played facts.


## Character sheet

```yaml
character_sheet:
  id: maera
  name: Maera
  aliases: null
  ancestry: null
  sex: null
  age: null
  role: Academy helper and guardian of Mira Thorne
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
  relationships:
    ward: mira-thorne
  assessment: null
  recorded_context: Guardian of academy minor Mira Thorne; assists the pilot school. No surname or other
    relationship supplied.
  approved_portrait_reference:
    appearance: Human female, 38; 5 ft 6 in, 165 lb. Solid, comfortably rounded build. Olive-brown skin,
      oval face, gray-green eyes. Dark brown hair in low braided bun, silver strands at temples.
    clothing: Russet dress, cream sleeves, practical apron; dark shawl with plain bronze pin.
    personality: Warm, composed, protective without overbearing behavior. Straightens objects while thinking,
      meets children at eye level; becomes very still when a boundary is crossed.
    gaps: Surname, previous occupation and whether Mira's relative or another appointed guardian.
    artwork_ref: artwork/character-references/maera.png
  source_refs:
  - entities/characters/maera.md
  - changes/chronicles/character-reference-design-approval.md
  - entities/factions/dragon-slayer-academy.md
  - changes/chronicles/vlcs-population-enrichment.md
  character_design_profile:
    classification: Prospective character design; use recorded facts wherever they exist
    apparent_age_for_art: '42'
    presentation_for_art: feminine-presenting
    visual_ancestry_or_form: humanoid
    appearance: Human female, 38; 5 ft 6 in, 165 lb. Solid, comfortably rounded build. Olive-brown skin,
      oval face, gray-green eyes. Dark brown hair in low braided bun, silver strands at temples.
    wardrobe_and_props: Russet dress, cream sleeves, practical apron; dark shawl with plain bronze pin.
    character_motivation: Wants Mira to study safely and have choices of her own.
    practice_and_professional_skills:
    - daily support
    - supervised school routines
    magic_and_healing: Ordinary nonmagical design. No personal spellcasting assigned.
    abilities_and_techniques:
    - 'Daily support: practical proficiency for roleplay and assessment.'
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
    portrait_reference: artwork/character-references/maera.png
  image_generator_prompt: 'Full-body medieval high fantasy character portrait of Maera, feminine-presenting,
    humanoid. Age presentation: 42. Appearance: Human female, 38; 5 ft 6 in, 165 lb. Solid, comfortably
    rounded build. Olive-brown skin, oval face, gray-green eyes. Dark brown hair in low braided bun, silver
    strands at temples. Clothing and posed props: Russet dress, cream sleeves, practical apron; dark shawl
    with plain bronze pin. Match the established face, build, colors and costume in artwork/character-references/maera.png
    if supplied as a reference image. Three-quarter stance, unobstructed face and hands, even natural
    light, muted neutral backdrop, realistic fabric and material texture. Props are illustrative. No lettering,
    extra people, active spell effects, hidden symbols, or scene-specific location clues.'
  living_profile:
    schema_version: 1
    kind: humanoid
    sections:
      appearance:
        distinctive_features:
          value: Human female, 38; 5 ft 6 in, 165 lb. Solid, comfortably rounded build. Olive-brown skin,
            oval face, gray-green eyes. Dark brown hair in low braided bun, silver strands at temples.
          evidence: player-approved-design
          source_refs: &id001
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/maera.md
          scope: design-reference
          visibility: player_known
        height:
          value:
            value: 66
            unit: in
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        weight:
          value:
            value: 165
            unit: lb
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        eyes:
          value: gray-green eyes
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        hair:
          value: Dark brown hair in low braided bun
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        build:
          value: Solid, comfortably rounded build
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        skin:
          value: Olive-brown skin
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
      equipment:
        clothing:
          value: Russet dress, cream sleeves, practical apron; dark shawl with plain bronze pin.
          evidence: player-approved-design
          source_refs:
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/maera.md
          scope: design-reference
          visibility: player_known
```
