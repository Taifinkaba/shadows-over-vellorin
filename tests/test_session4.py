"""Administrative balance changes can never be replayed as ordinary XP."""
from pathlib import Path
from copy import deepcopy
import unittest
from scripts import session4 as iv
from scripts.campaign_library import Library
from scripts.session_bridge import startup
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]


class SessionIV(unittest.TestCase):
    def test_once_only(self):
        receipts = iv.migration(ROOT)
        self.assertEqual(receipts, read_json(ROOT / iv.MIGRATION))
        self.assertRaises(ValueError, iv.migration, ROOT, receipts)
        self.assertEqual(sum(sum(r["allocation"]) for r in receipts[:-1]), 42)
        self.assertTrue(all(r["xp"] is None for r in receipts))
        hero = receipts[-1]
        self.assertEqual(hero["settled"], {"13": 2, "16": 2})
        self.assertEqual(hero["proposed"]["cha"], 25)
        self.assertEqual(iv.threshold(17), 27200)
        for r in receipts[:-1]:
            old, new = r["previous"], r["proposed"]
            for field in ("hp", "mp", "defense", "equipped_defense", "rank", "skills", "abilities"):
                self.assertEqual(old[field], new[field])
            self.assertEqual(new["xp"], iv.threshold(new["level"]))
            self.assertIn([new["hp_max"], new["mp_max"]], r["possible"])
            if r["character_id"] == "elira-dawnpetal":
                self.assertNotIn([60, 121], r["possible"])
                self.assertEqual((new["hp_max"], new["mp_max"]), (60, 119))
            else:
                self.assertIn(r["reported"], r["possible"])

    def test_no_extra_receipt(self):
        cp = read_json(ROOT / "state/checkpoint.json")
        ledger = read_json(ROOT / "state/finance-ledger.json")
        iv.validate_checkpoint(ROOT, cp)
        iv.validate_finances(ROOT, cp, ledger)
        rows = ledger["wandering_accounts"]["earned-personal-purse"]["day277_reconciliation"]["postings"]
        self.assertEqual(sum(row["cp"] for row in rows), -10856)
        self.assertRaises(ValueError, iv.closing_ledger, ROOT, cp, rows+[rows[-1]])
        self.assertRaises(ValueError, iv.validate_checkpoint, ROOT, dict(cp, time="16:31"))
        altered = deepcopy(cp)
        altered["theron"]["cha"] += 4
        self.assertRaises(ValueError, iv.validate_checkpoint, ROOT, altered)

    def test_visibility_and_custody(self):
        gm = startup(ROOT)
        self.assertEqual(gm["checkpoint"]["status"], "ENDED")
        self.assertEqual(gm["session4"]["contract"]["paid_cp"], 0)
        self.assertEqual(gm["session4"]["contract"]["restitution"], 27)
        public = Library(ROOT)
        self.assertFalse(any(k.startswith("s4:") for k in public.rows))
        self.assertFalse(public.search(query="Northern Veil")["results"])
        self.assertEqual(Library(ROOT, gm=True).dossier("s4:oswin-senior-wagon-driver")["content"]["start_day"], 281)
