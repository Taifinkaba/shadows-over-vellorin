"""Explicit historical fixture selection; never rewrite actual campaign authorities."""
import json
import re

import yaml
from pathlib import Path


def restore_pre_session_events(root):
    """Use the registry before Day 241 for historical checkpoint fixtures."""
    (root/"state/events/registry.json").write_bytes(Path(__file__).with_name("fixtures").joinpath("day117-events.json").read_bytes())


def restore_day156(root):
    restore_pre_session_events(root)
    (root/'state/checkpoint.json').write_bytes((root/'archive/checkpoints/year848-day156-2015.json').read_bytes())
    (root/'state/finance-ledger.json').write_bytes((root/'archive/checkpoints/year848-day156-finance-ledger.json').read_bytes())
    for path,content in json.loads((root/'archive/checkpoints/year848-day156-entity-records.json').read_text()).items():
        (root/path).write_text(content)


def restore_unresolved_day181(root):
    restore_pre_session_events(root)
    snapshot=json.loads((root/'archive/checkpoints/year848-day181-unresolved-adoption.json').read_text())
    for path,key in [('state/checkpoint.json','checkpoint'),('state/finance-ledger.json','ledger')]:
        (root/path).write_text(json.dumps(snapshot[key]))
    for path,content in snapshot['entity_records'].items():(root/path).write_text(content)
    (root/'entities/locations/briarstone-cottage.md').write_text(snapshot['cottage_record'])


DAY196_MANIFEST = Path(__file__).with_name('fixtures') / 'day196-authority-revisions.json'
DAY196_REVISED_AUTHORITIES = json.loads(DAY196_MANIFEST.read_text())['revisions']


SUNCREST262_MANIFEST = DAY196_MANIFEST.with_name('suncrest262-authority-revisions.json')
SUNCREST262_REVISED_AUTHORITIES = json.loads(SUNCREST262_MANIFEST.read_text())['revisions']


def restore_day196(root):
    restore_pre_session_events(root)
    for name in ('checkpoint', 'finance-ledger'):
        suffix = '' if name == 'checkpoint' else '-finance-ledger'
        (root/f'state/{name}.json').write_bytes(
            (root/f'archive/checkpoints/year848-day196{suffix}.json').read_bytes())

    restore_checkpoint_owner_values(root)


def restore_checkpoint_owner_values(root):
    restore_pre_session_events(root)
    checkpoint = json.loads((root/'state/checkpoint.json').read_text())
    for relative in ('characters/theron-ashvale.md', 'mechanics/party-finances.md'):
        path = root/'entities'/relative
        text = path.read_text()
        block = re.search(r'(?m)^checkpoint_values:\n(?:  .*\n)+', text)[0]
        values = yaml.safe_load(block)['checkpoint_values']
        for key in values:
            section, _, field = key.partition('.')
            values[key] = checkpoint[section][field] if field else checkpoint[section]
        path.write_text(text.replace(block, yaml.safe_dump({'checkpoint_values': values}, sort_keys=False)))


def restore_reconciled_day181(root, fixture):
    """Restore the historical endpoint and its approved reconciliation delta."""
    restore_unresolved_day181(root)
    delta = json.loads(fixture.read_text())
    path = root / 'state/checkpoint.json'
    checkpoint = json.loads(path.read_text())
    fields = delta['checkpoint']
    checkpoint['context']['projects']['briarstone_repairs'] = fields.pop('briarstone_repairs')
    checkpoint['provenance']['mp_bridge'] = fields.pop('mp_bridge')
    checkpoint.update(fields)
    path.write_text(json.dumps(checkpoint))
    path = root / 'state/finance-ledger.json'
    ledger = json.loads(path.read_text())
    ledger.update(delta['ledger'])
    path.write_text(json.dumps(ledger))

CHARACTER_SHEET_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('character-sheet-authority-revisions.json').read_text()
)['revisions']


YEAR851_MANIFEST = DAY196_MANIFEST.with_name('year851-day160-authority-revisions.json')
YEAR851_REVISED_AUTHORITIES = json.loads(YEAR851_MANIFEST.read_text())['revisions']


YEAR852_MANIFEST = DAY196_MANIFEST.with_name('year852-day1-authority-revisions.json')
YEAR852_REVISED_AUTHORITIES = json.loads(YEAR852_MANIFEST.read_text())['revisions']


DRAGON_REFERENCE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('dragon-humanoid-reference-revisions.json').read_text()
)['revisions']


TWIN_SWORD_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('twin-sword-authority-revisions.json').read_text()
)['revisions']


YEAR852_CLOSE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year852-day365-authority-revisions.json').read_text()
)['revisions']

YEAR853_HOLLOW_VEIL_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year853-authority-revisions.json').read_text()
)['revisions']

WESTBRIDGE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year853-day52-authority-revisions.json').read_text()
)['revisions']

DAY52_CLEANUP_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year853-day52-cleanup-revisions.json').read_text()
)['revisions']

HISTORICAL_LINK_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('historical-reference-links-revisions.json').read_text()
)['revisions']

CHARACTER_ENRICHMENT_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('character-sheet-enrichment-revisions.json').read_text()
)['revisions']

COMPLETE_CHARACTER_DESIGN_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('complete-character-design-revisions.json').read_text()
)['revisions']

DAY145_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year853-day145-authority-revisions.json').read_text()
)['revisions']

CONFLUENCE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year857-day173-authority-revisions.json').read_text()
)['revisions']

BEYOND_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year859-day74-authority-revisions.json').read_text()
)['revisions']

WORLDROOT_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year860-day60-authority-revisions.json').read_text()
)['revisions']

DRAGON_OVERHAUL_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('dragon-registry-overhaul-revisions.json').read_text()
)['revisions']

ETERNAL_LEGACY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year860-day365-authority-revisions.json').read_text()
)['revisions']

WANDERING_BARD_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year861-day102-authority-revisions.json').read_text()
)['revisions']

HIDDEN_TREASURES_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year862-day61-authority-revisions.json').read_text()
)['revisions']

VLRS_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlrs-authority-revisions.json').read_text()
)['revisions']

MASK_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('year862-day117-authority-revisions.json').read_text()
)['revisions']

VLCS_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-authority-revisions.json').read_text()
)['revisions']

POPULATION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-population-authority-revisions.json').read_text()
)['revisions']

COMPLETION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-completion-authority-revisions.json').read_text()
)['revisions']

ADOPTION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-adoption-authority-revisions.json').read_text()
)['revisions']

POPULATION_COMPLETION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-population-completion-authority-revisions.json').read_text()
)['revisions']

ARTWORK_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-artwork-authority-revisions.json').read_text()
)['revisions']

ARTWORK_ADOPTION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('vlcs-finalization-authority-revisions.json').read_text()
)['revisions']

SHARED_EVENT_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('living-world-event-foundation-revisions.json').read_text()
)['revisions']

NAMING_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('living-world-naming-revisions.json').read_text()
)['revisions']

CULTURE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('living-world-culture-revisions.json').read_text()
)['revisions']

AGENCY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name('living-world-agency-revisions.json').read_text()
)['revisions']

# Current-owner lookups use the latest digest; preservation checks walk both windows.
COMBAT_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-combat-revisions.json").read_text()
)["revisions"]


ECONOMY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-economy-revisions.json").read_text()
)["revisions"]


INVENTORY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-inventory-revisions.json").read_text()
)["revisions"]


MAGIC_TAXONOMY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-magic-taxonomy-revisions.json").read_text()
)["revisions"]


SPELL_REGISTRY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-spell-registry-revisions.json").read_text()
)["revisions"]


MAGIC_PROGRESSION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-magic-progression-revisions.json").read_text()
)["revisions"]


MAGIC_EDUCATION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-magic-education-revisions.json").read_text()
)["revisions"]


MAGIC_ENGINEERING_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-magic-engineering-revisions.json").read_text()
)["revisions"]


ADVANCED_MAGIC_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-advanced-magic-revisions.json").read_text()
)["revisions"]


ECOLOGY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-ecology-revisions.json").read_text()
)["revisions"]


MYTHOLOGY_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-mythology-revisions.json").read_text()
)["revisions"]


RELIGION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-religion-revisions.json").read_text()
)["revisions"]


FACTION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-factions-revisions.json").read_text()
)["revisions"]


UNDERWORLD_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-underworld-revisions.json").read_text()
)["revisions"]


GUILD_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-guild-revisions.json").read_text()
)["revisions"]


QUEST_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-quest-revisions.json").read_text()
)["revisions"]


TRAVEL_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-travel-revisions.json").read_text()
)["revisions"]


RELEASE_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("living-world-release-revisions.json").read_text()
)["revisions"]


SESSION3_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("session3-revisions.json").read_text()
)["revisions"]


PROGRESSION_REVISIONS = json.loads(
    DAY196_MANIFEST.with_name("character-progression-revisions.json").read_text()
)["revisions"]

SESSION4_REVISIONS = json.loads(DAY196_MANIFEST.with_name("session4-revisions.json").read_text())["revisions"]

YEAR853_REVISIONS = YEAR853_HOLLOW_VEIL_REVISIONS | WESTBRIDGE_REVISIONS | DAY52_CLEANUP_REVISIONS | HISTORICAL_LINK_REVISIONS | CHARACTER_ENRICHMENT_REVISIONS | COMPLETE_CHARACTER_DESIGN_REVISIONS | DAY145_REVISIONS | CONFLUENCE_REVISIONS | BEYOND_REVISIONS | WORLDROOT_REVISIONS | DRAGON_OVERHAUL_REVISIONS | ETERNAL_LEGACY_REVISIONS | WANDERING_BARD_REVISIONS | HIDDEN_TREASURES_REVISIONS | VLRS_REVISIONS | MASK_REVISIONS | VLCS_REVISIONS | POPULATION_REVISIONS | COMPLETION_REVISIONS | ADOPTION_REVISIONS | POPULATION_COMPLETION_REVISIONS | ARTWORK_REVISIONS | ARTWORK_ADOPTION_REVISIONS | SHARED_EVENT_REVISIONS | NAMING_REVISIONS | CULTURE_REVISIONS | AGENCY_REVISIONS | COMBAT_REVISIONS | ECONOMY_REVISIONS | INVENTORY_REVISIONS | MAGIC_TAXONOMY_REVISIONS | SPELL_REGISTRY_REVISIONS | MAGIC_PROGRESSION_REVISIONS | MAGIC_EDUCATION_REVISIONS | MAGIC_ENGINEERING_REVISIONS | ADVANCED_MAGIC_REVISIONS | ECOLOGY_REVISIONS | MYTHOLOGY_REVISIONS | RELIGION_REVISIONS | FACTION_REVISIONS | UNDERWORLD_REVISIONS | GUILD_REVISIONS | QUEST_REVISIONS | TRAVEL_REVISIONS | RELEASE_REVISIONS | SESSION3_REVISIONS | PROGRESSION_REVISIONS | SESSION4_REVISIONS
