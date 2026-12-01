import unittest
from copy import deepcopy
from pathlib import Path

from scripts import session_beyond
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]


class BeyondTheVeilTests(unittest.TestCase):
    def test_checkpoint_rejects_unsupported_progress_and_defense(self):
        state = read_json(ROOT / 'archive/checkpoints/year859-day74.json')
        for mutate in (
            lambda entry: entry['provenance']['boundary'].update(crossed=True),
            lambda entry: entry['theron'].update(level=14),
            lambda entry: entry['resources'].update(bracers_defense_bonus=5),
        ):
            modified = deepcopy(state)
            mutate(modified)
            with self.assertRaises(ValidationError):
                session_beyond.validate_checkpoint(ROOT, modified)

    def test_finances_reject_posting_an_internal_or_unverified_movement(self):
        state = read_json(ROOT / 'archive/checkpoints/year859-day74.json')
        ledger = read_json(ROOT / 'archive/checkpoints/year859-day74-finance-ledger.json')
        for mutate in (
            lambda entry: entry['year859_internal_transfers'][0].update(cash_effect_cp=-10000),
            lambda entry: entry['bridge'].update(prior_bridge_verified=True),
            lambda entry: entry['year859_foreign_account'].update(combined_with_domestic=True),
        ):
            modified = deepcopy(ledger)
            mutate(modified)
            with self.assertRaises(ValidationError):
                session_beyond.validate_finances(ROOT, state, modified)
