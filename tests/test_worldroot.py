from copy import deepcopy
from pathlib import Path
import unittest

from scripts import session_worldroot
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]


class WorldrootTests(unittest.TestCase):
    def test_checkpoint_rejects_unplayed_mode_and_cross_pool_changes(self):
        state = read_json(ROOT / 'archive/checkpoints/year860-day60.json')
        for mutate in (
            lambda entry: entry['provenance']['worldroot'].update(transformed=True),
            lambda entry: entry['provenance']['worldroot'].update(next_operation='primordial-hunt'),
            lambda entry: entry['resources']['aux_mana']['sovereign-eclipse'].update(current=120000),
        ):
            changed = deepcopy(state)
            mutate(changed)
            with self.assertRaises(ValidationError):
                session_worldroot.validate_checkpoint(ROOT, changed)

    def test_ledger_rejects_reposted_costs_and_prizes(self):
        state = read_json(ROOT / 'archive/checkpoints/year860-day60.json')
        ledger = read_json(ROOT / 'archive/checkpoints/year860-day60-finance-ledger.json')
        for mutate in (
            lambda entry: entry['transactions'].append(entry['transactions'][-1]),
            lambda entry: entry['year860_internal_transfers'][0].update(cash_effect_cp=10000),
        ):
            changed = deepcopy(ledger)
            mutate(changed)
            with self.assertRaises(ValidationError):
                session_worldroot.validate_finances(
                    ROOT, state, changed, academy=read_json(ROOT / 'archive/checkpoints/year860-day60-dsi-finance-ledger.json'))
