# Vellorin Naming and Identity Registry

VNIR derives names from the [entity index](../index.json), VLCS character sheets, the reviewed People of Vellorin policy, public VLRS perceptions and the species and lineage registry. The [record schema](../state/naming/record.schema.json) admits additional given, family, surname, clan and house names, patronymics and matronymics, titles and epithets, nicknames and historical spellings, pronunciation, confirmed family, and provenance. Fields without evidence stay null. A position in a display name is never authority for a name component, family relationship, species, birthplace, residence, citizenship or culture.

The all-index audit covers characters, historical characters, dragons, spirits, other creatures and animals, settlements and other locations, businesses, factions, Guilds, equipment, artifacts, spellbooks, quests, vehicles, plants and religious or cultural designations wherever they have an indexed owner. Ship names or other names present only in prose await registration when independently established. No rows are invented from prose. Type categories come from the index.

## Identity and publication

Existing owner and role-specific sources retain authority over the underlying player character, his historical designations, and each public perception. VNIR reads reviewed public perception names as independent handles and never projects a canonical-to-persona connection. Discovery and recognition remain with the observer-specific authorities and private GM receipts. A lookup result is not evidence that a character recognized someone. Derived public output is limited to reviewed People of Vellorin names, public VLRS persona handles, and explicitly reviewed noncharacter labels. The 4 sealed index entries contribute only to aggregate coverage. The global audit publishes no private names or pair lists; only independently reviewed public collisions have visible labels.

The [collision review](../state/naming/collision-review.json) points to the nine existing authority cases without repeating restricted candidate names. It preserves three unresolved historical reviews and six established distinct-record decisions. Where all affected owners are independently visible, the lookup can report an exception for their current spelling. An exception for a historical pair grants no blanket permission to rename anyone or to introduce an additional confusing name. The Vespara and Vespera records remain separate. The two Brambles and two Flints are documented as distinct animals by their respective creature records.

The [kinship evidence](../state/characters/access.json) exposes only reviewed family edges. Shared spelling by itself supplies neither kinship nor evidence of unrelatedness. Existing Ashvale and Thornroot relatives remain linked where evidenced. The Voss distinctions do not decide kinship; Vale is simply a recurring spelling in the corpus. The registry can describe confirmed relatives, confirmed unrelated individuals, common or assumed surnames, shared historical affiliations, and unresolved relationships when supported.

## Name creation and scene lookup

1. Check the current name, role and canonical owner before generating a fresh identity. A background person may remain anonymous or use a role label. A naturally introduced given name can be kept in session notes; use recent-name checks until evidence supports a recurring owner.
2. Retrieve the relevant species, region and cultural evidence. Residence alone does not select a culture or name structure. Use the [resources](../state/naming/resources.json) as linguistic research aids, retaining language, time period, orthography and order within a pack. They represent inspiration and set no canon demographic patterns. Use personally consistent mixed naming only where background supports it.
3. Choose a structure suitable for the owner. Mononyms, multiple given names, parent-name sequences, clan or house references, geographic or occupational bynames, religious or chosen names, epithets, hereditary and compound names can coexist. The fictional pack generates repeatable proposals; research packs require caller-supplied, independently reviewed components from the selected tradition. Species guidance leaves True Dragon forms, spirits and constructs with individual rules. Relevant regions have explicit open convention fields.
4. Compare candidate spellings, aliases and supplied pronunciations. Exact matches block a new proposal; local and recent-scene similarity is a strong warning. General spelling similarities and recurrent affixes are warnings. Shared surnames and compound forms are meaningful only with evidence. The configurable audit thresholds are practical prompts, not a permanent ban list.
5. Select and document suitable names only after authorization or actual play. Update the original owner and index where needed. Use the [shared event framework](shared-event-ledger.md) for played registration, name changes, alias adoption, discovery, recognition or authorized corrections. Preparation and registry regeneration create no event or campaign time change.

```sh
python scripts/name_registry.py resolve 'Flint'
python scripts/name_registry.py context --party crossroads-company --recent veyla-thornroot
python scripts/name_registry.py check 'Demo Proposedname' --location Caelthorne --recent-name 'Demo Similarname'
python scripts/name_registry.py candidates --seed 42 --entity-type locations --limit 2
python scripts/character_context.py --mode naming --faction crossroads-company
python scripts/validate_names.py
```

The public audit is reproducible with `python scripts/name_registry.py audit-summary d2b17a9`. The check flags exact full-name and alias collisions, and flags matching given names across the directory with stronger warnings for the current scene. For a family-first proposal, pass the given component with `--given`. The candidate commands only emit proposals. The approved owner IDs, chronology, relationships, finances and artwork are unaffected.
