---
id: perrin
type: characters
status: canon
visibility: gm-reference
source_refs:
- archive/session-handoffs/year848-day124-user-handoff.txt
- changes/chronicles/character-reference-design-approval.md
---

# Perrin

Rear guard at North Return House; cooperatively surrendered and secured unharmed. One of three current expedition detainees, guarded nonlethally by Garrick; no transfer or punishment.


## Player-approved character reference design

Approved from the supplied character-sheet draft in [character-reference-design-approval](../../changes/chronicles/character-reference-design-approval.md). The appearance, clothing and mannerisms below are new reference design approved for repository use, not recovered historical observations. They do not establish a sighting, whereabouts, inventory acquisition, guilt, abilities, kinship or past action. Reference ages are design values, not a calendar advance; exact measurements not supplied below remain unspecified.

- **Recorded role and continuity:** North Return House rear guard; cooperatively surrendered unharmed. Nonlethal Garrick custody at Day124.
- **Sex, ancestry, age, measurements and appearance:** Human male, 32; 5 ft 10 in, 180 lb. Compact sturdy build, medium tan skin, brown eyes, broken-looking nose. Cropped dark brown hair, short stubble.
- **Clothing and image-reference equipment:** Worn padded jack, plain wool layers, scuffed boots. Historical guard depiction may include simple spear and belt knife.
- **Personality, mannerisms and speech:** Practical, responsive to clear danger. Shifts weight, checks colleagues before committing, visibly relaxes with clear instructions.
- **Historical gaps and boundaries:** Employer details, background, individual culpability and later disposition. Depiction equipment does not grant current inventory or rearm a detainee.


## Character portrait

![Perrin — approved character reference portrait](../../artwork/character-references/perrin.png)

[Portrait gallery](../../artwork/character-references/README.md) · [Approved design provenance](../../changes/chronicles/character-reference-design-approval.md). Generated from the approved reference description; incidental visual details and background are artistic interpretation, not additional played facts.


## Character sheet

```yaml
character_sheet:
  id: perrin
  name: Perrin
  aliases: null
  ancestry: null
  sex: null
  age: null
  role: North Return House rear guard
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
  recorded_context: Rear guard at North Return House; cooperatively surrendered and secured unharmed.
    One of three current expedition detainees, guarded nonlethally by Garrick; no transfer or punishment.
  approved_portrait_reference:
    appearance: Human male, 32; 5 ft 10 in, 180 lb. Compact sturdy build, medium tan skin, brown eyes,
      broken-looking nose. Cropped dark brown hair, short stubble.
    clothing: Worn padded jack, plain wool layers, scuffed boots. Historical guard depiction may include
      simple spear and belt knife.
    personality: Practical, responsive to clear danger. Shifts weight, checks colleagues before committing,
      visibly relaxes with clear instructions.
    gaps: Employer details, background, individual culpability and later disposition. Depiction equipment
      does not grant current inventory or rearm a detainee.
    artwork_ref: artwork/character-references/perrin.png
  source_refs:
  - entities/characters/perrin.md
  - changes/chronicles/character-reference-design-approval.md
  - changes/chronicles/vlcs-population-enrichment.md
  character_design_profile:
    classification: Prospective character design; use recorded facts wherever they exist
    apparent_age_for_art: '33'
    presentation_for_art: masculine-presenting
    visual_ancestry_or_form: humanoid
    appearance: Human male, 32; 5 ft 10 in, 180 lb. Compact sturdy build, medium tan skin, brown eyes,
      broken-looking nose. Cropped dark brown hair, short stubble.
    wardrobe_and_props: Worn padded jack, plain wool layers, scuffed boots. Historical guard depiction
      may include simple spear and belt knife.
    character_motivation: Wants his own actions assessed individually.
    practice_and_professional_skills:
    - rear-guard positioning
    - team signals
    magic_and_healing: Ordinary nonmagical design. No personal spellcasting assigned.
    abilities_and_techniques:
    - 'Rear-guard positioning: practical proficiency for roleplay and assessment.'
    unassessed_stat_proposal:
      hp_max: 28
      base_defense: 12
      str: 12
      dex: 13
      con: 12
      int: 10
      wis: 11
      cha: 10
      mp_max: 0
    portrait_reference: artwork/character-references/perrin.png
  image_generator_prompt: 'Full-body medieval high fantasy character portrait of Perrin, masculine-presenting,
    humanoid. Age presentation: 33. Appearance: Human male, 32; 5 ft 10 in, 180 lb. Compact sturdy build,
    medium tan skin, brown eyes, broken-looking nose. Cropped dark brown hair, short stubble. Clothing
    and posed props: Worn padded jack, plain wool layers, scuffed boots. Historical guard depiction may
    include simple spear and belt knife. Match the established face, build, colors and costume in artwork/character-references/perrin.png
    if supplied as a reference image. Three-quarter stance, unobstructed face and hands, even natural
    light, muted neutral backdrop, realistic fabric and material texture. Props are illustrative. No lettering,
    extra people, active spell effects, hidden symbols, or scene-specific location clues.'
  living_profile:
    schema_version: 1
    kind: humanoid
    sections:
      appearance:
        distinctive_features:
          value: Human male, 32; 5 ft 10 in, 180 lb. Compact sturdy build, medium tan skin, brown eyes,
            broken-looking nose. Cropped dark brown hair, short stubble.
          evidence: player-approved-design
          source_refs: &id001
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/perrin.md
          scope: design-reference
          visibility: player_known
        height:
          value:
            value: 70
            unit: in
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        weight:
          value:
            value: 180
            unit: lb
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        eyes:
          value: brown eyes
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        hair:
          value: Cropped dark brown hair
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        build:
          value: Compact sturdy build, medium tan skin, brown eyes, broken-looking nose
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
        skin:
          value: medium tan skin
          evidence: player-approved-design
          source_refs: *id001
          scope: design-reference
          visibility: player_known
      equipment:
        clothing:
          value: Worn padded jack, plain wool layers, scuffed boots. Historical guard depiction may include
            simple spear and belt knife.
          evidence: player-approved-design
          source_refs:
          - changes/chronicles/character-reference-design-approval.md
          - entities/characters/perrin.md
          scope: design-reference
          visibility: player_known
```
