"""Check current read-only projections and the original Day 60 snapshot."""

from pathlib import Path
import unittest
from snapshot_helpers import current_scene

from scripts.economy import financial_report
from scripts.gm_dashboard import build_dashboard
from scripts.validate import read_json


ROOT = Path(__file__).resolve().parents[1]


class EternalLegacyTests(unittest.TestCase):
    def test_wandering_dashboard_projects_current_pools_and_cash(self):
        sections = build_dashboard(ROOT)['sections']
        self.assertEqual(sections['current_scene']['time']['value'], current_scene(ROOT)["time"])
        cp = read_json(ROOT / 'state/checkpoint.json')
        hero = sections['theron']
        self.assertEqual(hero['mp']['value'], cp['theron']['mp'])
        self.assertEqual(hero['staff_mp']['value'], cp['resources']['staff_mp'])
        self.assertEqual(hero['auxiliary_mana']['value']['white-runeblade']['current'], cp['resources']['aux_mana']['white-runeblade']['current'])
        self.assertEqual(hero['public_identity']['value'], cp['provenance']['wandering_bard']['public_identity'])
        self.assertEqual(hero['equipped_defense']['value'], cp['resources']['equipped_defense'])
        self.assertIsNone(hero['staff_mp']['as_of'])
        self.assertFalse(hero['chronos_eye_locked']['value'])
        self.assertTrue(hero['dragon_slayer_locked']['value'])
        ledger = read_json(ROOT / 'state/finance-ledger.json')
        cash = financial_report(ROOT)['cash_position']
        self.assertEqual(cash['controlled']['amount_cp'], ledger['endpoint']['total_cp'])
        self.assertEqual(cash['committed_unpaid']['amount_cp'], ledger['year860_domestic_allocations_cp']['healing_springs_commitment'])
        self.assertIsNone(cash['uncommitted']['amount_cp'])
        for ident in ('earned-personal-purse', 'original-emergency-reserve'):
            self.assertEqual(cash[ident]['amount_cp'], ledger['wandering_accounts'][ident]['balance_cp'])
            self.assertIn(ledger['as_of']['date'], cash[ident]['verified_date'])
