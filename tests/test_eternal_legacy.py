"""Check current read-only projections and the original Day 60 snapshot."""

from pathlib import Path
import unittest

from scripts import session_eternal_legacy, session_worldroot
from scripts.economy import financial_report
from scripts.gm_dashboard import build_dashboard
from scripts.validate import read_json


ROOT = Path(__file__).resolve().parents[1]


class EternalLegacyTests(unittest.TestCase):
    def test_wandering_dashboard_projects_current_pools_and_cash(self):
        sections = build_dashboard(ROOT)['sections']
        self.assertEqual(sections['current_scene']['time']['value'], '21:00')
        hero = sections['theron']
        self.assertEqual(hero['mp']['value'], 7180)
        self.assertEqual(hero['staff_mp']['value'], 100_000)
        self.assertEqual(hero['auxiliary_mana']['value']['white-runeblade']['current'], 8000)
        self.assertEqual(hero['public_identity']['value'], 'Duskiel')
        self.assertEqual(hero['equipped_defense']['value'], 78)
        self.assertIsNone(hero['staff_mp']['as_of'])
        self.assertFalse(hero['chronos_eye_locked']['value'])
        self.assertTrue(hero['dragon_slayer_locked']['value'])
        cash = financial_report(ROOT)['cash_position']
        self.assertEqual(cash['controlled']['amount_cp'], 55_818_800)
        self.assertEqual(cash['committed_unpaid']['amount_cp'], 2_000_000)
        self.assertIsNone(cash['uncommitted']['amount_cp'])
        self.assertEqual(cash['earned-personal-purse']['amount_cp'], 165_647)
        self.assertEqual(cash['original-emergency-reserve']['amount_cp'], 42_420)

    def test_year860_close_still_validates_on_its_own_evidence(self):
        prefix = ROOT / 'archive/checkpoints'
        state = read_json(prefix / 'year860-day365.json')
        cash = read_json(prefix / 'year860-day365-finance-ledger.json')
        session_eternal_legacy.validate_checkpoint(ROOT, state)
        session_eternal_legacy.validate_finances(ROOT, state, cash)

    def test_day60_still_validates_on_its_own_evidence(self):
        prefix = ROOT / 'archive/checkpoints'
        state = read_json(prefix / 'year860-day60.json')
        cash = read_json(prefix / 'year860-day60-finance-ledger.json')
        academy = read_json(prefix / 'year860-day60-dsi-finance-ledger.json')
        session_worldroot.validate_checkpoint(ROOT, state)
        session_worldroot.validate_finances(ROOT, state, cash, academy=academy)
