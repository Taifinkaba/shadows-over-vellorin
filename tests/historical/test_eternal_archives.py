"""Audit the archived Year 860 and Day 60 closes."""

from pathlib import Path
import unittest

from scripts import session_eternal_legacy, session_worldroot
from scripts.validate import read_json


ROOT = Path(__file__).resolve().parents[2]


class EternalLegacyTests(unittest.TestCase):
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
