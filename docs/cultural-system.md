# Vellorin Living Culture System

Use VLCuS with the [Living Character System](../entities/mechanics/living-character-system.md), [VNIR](naming-conventions.md), the species registry, VLRS, and the atlas. Keep a distinction between named locations, political design, lived cultural evidence and prospective editorial studies. The [registry](../state/cultures/registry.json) and [schema](../state/cultures/registry.schema.json) route these references. A region can contain several references and a study can apply across several regions. A cultural association is never automatic character membership.

## Current evidence and boundaries

The eleven regional records cover Caelthorne, Valedorn, Rivermere League, Ironhollow Holds, Elyndor, Frostmarch, Northern Marches, Worldroot, Aetherion, Velshore and Tiravel. Caelthorne’s crown administration, Rivermere’s river-trade role, Tiravel’s visited maritime setting, Aetherion’s institute and transit city, and the independent Worldroot dragon references come from existing owners. The approved geographic designs retain their scope and limits. Frostmarch and Northern Marches remain distinct. The four cross-region design studies cover workshop exchange, river and coastal commerce, cold-weather settlements, and woodland households.

Existing source links cover Duskiel’s forty-song repertoire, instrument craftsmanship, botanical collection evidence, the Year 860 festival of theatre and exhibitions, and Veyla’s leather armor reference. A botanical specimen is not a recipe, dietary practice, stock entry or price. Festival references carry historical dates without scheduling new events. Sacred Healing Theory, Spirit Magic, Dragon Covenants and other spiritual authorities remain separate. The framework adds no deity, active religion, new property, practice, mastery, or learned music.

No structured personal ethnic or ancestral background, religious observance or named-language proficiency passed the current evidence audit. An unrecorded value stays unknown. An explicit absence of affiliation is a sourced personal statement, separate from an unknown one. No exact population shares, historic migrations, population origins or new language grammars are established.

## Character creation, attire, and voice

Record personal facts through the existing VLCS profile, with evidence, source, scope and visibility. Keep species, subspecies, ethnic heritage, mixed ancestry, ancestral region, birthplace, upbringing, nationality, citizenship and current residence separate. A visited scene location does not establish residence. Use the cultural profile section for individual traditions, personal preferences, language evidence, and observance. The public view projects only reviewed established or adopted claims. Do not infer any of these fields from a name, phenotype, art, profession or relationship.

Use concrete physical details such as complexion and undertone, pigmentation, facial structure, eyes, texture and cut of hair, posture, grooming, scars, body and age. Preserve approved measurements. Vary appearances and histories among humans and within other applicable species, including in commonplace roles, leadership, manual work, scholarship, art and established local households. A culturally varied resident can be native to any region. Four prospective cross-region reference studies and sixteen material or representational studies link to language-specific VNIR inspiration packs. Treat these as inspiration rather than importing Earth populations or treating fictional diversity as an ethnic quota. Preserve individual voice, pace, formality, humor and terminology through actual evidence. Avoid phonetic caricature.

Use the [wardrobe reference](../state/cultures/wardrobe.json) for clothing and its existing equipment or approved image references. Style can vary by person, season, work, activity and access to materials. A draft outfit stays out of ownership and equipment references until an authoritative acquisition is recorded. Maintain clothing and visual continuity and use the appropriate approved identity, era and form when retrieving artwork.

## Retrieval and audit

```sh
python scripts/character_context.py veyla-thornroot --mode culture
python scripts/character_context.py --mode culture --location Caelthorne
python scripts/culture_context.py --region Caelthorne --design
python scripts/culture_context.py --topic festivals
python scripts/casting_audit.py
python scripts/validate_cultures.py
```

The [diversity audit](../state/cultures/diversity-audit.json) tallies supplied text and recorded measurements across the indexed cast. It records independent evidence gaps and frequency patterns. Measurement ranges combine supported reference readings across applicable species and are not demographics or targets. Repeated terms are editorial signals; text matching does not assess individual similarity or portrait accuracy. Artwork coverage checks the recorded approved owner and references, without examining images for private traits.

New migration, residence, alias discovery, citizenship, family, language learning, observance, clothing acquisition, festival participation and cultural exchange belong in played session reconciliation when evidenced. Route them through existing character, relationship, inventory, calendar and shared-event owners. Private evidence and restricted identity links stay outside this public checkout.
