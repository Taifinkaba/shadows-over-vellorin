"""Restore archived fixtures in temporary checkouts."""
import json
from pathlib import Path
import re

import yaml

from scripts.campaign_calendar import CampaignMoment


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


def restore_day196(root):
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


def current_scene(root):
    """Read the canonical fields that every live dashboard projects."""
    cp = json.loads((root / "state/checkpoint.json").read_text())
    return {key: cp[key] for key in ("date", "time", "location", "status")}


def current_event_stamp(root, *, minutes=0):
    """Date synthetic events relative to the checkpoint, including year rollovers."""
    checkpoint = current_scene(root)
    year, day = map(int, checkpoint["date"].split()[1::2])
    moment = CampaignMoment.from_stamp(dict(year=year, day=day, time=checkpoint["time"]))
    stamp = moment.add(minutes=minutes).stamp()
    return {f"campaign_{key}": value for key, value in stamp.items()}
