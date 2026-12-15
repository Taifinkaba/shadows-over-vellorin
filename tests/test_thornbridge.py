from copy import deepcopy
from pathlib import Path
import unittest

from scripts.session_bridge import startup, handoff
from scripts.thornbridge import validate_supplement, validate_checkpoint, validate_finances
from scripts.validate import read_json, ValidationError

ROOT = Path(__file__).resolve().parents[1]


class Thornbridge(unittest.TestCase):
    def test_closing_context(self):
        cp = read_json(ROOT / "state/checkpoint.json")
        validate_checkpoint(ROOT, cp)
        view = startup(ROOT, scene=True)
        self.assertEqual(view["session3"], read_json(ROOT / "state/session3.json"))
        self.assertEqual(view["persona"], "Duskiel")
        self.assertIn("public rank E", handoff(ROOT))
        self.assertIn("Day 242 evening", handoff(ROOT))
        self.assertEqual(view["session3"]["research"]["mental"]["subjective_minutes"], 24*10)
        cp["time"] = "22:31"
        with self.assertRaises(ValidationError):
            validate_checkpoint(ROOT, cp)

    def test_cash_isolation(self):
        cp = read_json(ROOT / "state/checkpoint.json")
        ledger = read_json(ROOT / "state/finance-ledger.json")
        validate_finances(ROOT, cp, ledger)
        for key, value in [("golden_crown_currency", 2275500+371500), ("distribution", 18100),
                           ("unearned", 0), ("allocation_parent", "earned-personal-purse")]:
            with self.subTest(key=key), self.assertRaises(ValidationError):
                altered = deepcopy(ledger)
                altered["session3_reports_cp"][key] = value
                validate_finances(ROOT, cp, altered)
        ledger["transactions"].append(ledger["transactions"][-1])
        with self.assertRaises(ValidationError):
            validate_finances(ROOT, cp, ledger)

    def test_unsupported_changes(self):
        baseline = read_json(ROOT / "state/session3.json")
        for path, value in [
            ("elapsed_minutes", 178890), ("events", baseline["events"]*2),
            ("legion.total", 2602), ("legion.manifest_limit", 2595),
            ("legion.automatic_remote_extraction", True), ("research.mental.certified", 48),
            ("construction.links.controlled_km", 15), ("construction.encore.demonstrated_mp", 100000),
            ("companions.cure_confirmed", True), ("companions.closing_supplies", {}),
            ("transport.Duskiel.horses", 19), ("transport.Duskiel.vehicles.Utility cart", "damaged"),
            ("salvage.owner", "Venom"), ("salvage.blue_crystals", 15),
            ("relationships.liora.romance", True), ("relationships.liora.discovery_grants", ["Theron"]),
            ("relationships.vespara_face_seen", True), ("company.duskiel_commands", True),
            ("contract.paid", True), ("appointment.day", 241)]:
            changed = node = deepcopy(baseline)
            *prefix, key = path.split(".")
            for part in prefix:
                node = node[part]
            node[key] = value
            with self.subTest(path=path), self.assertRaises(ValidationError):
                validate_supplement(changed)
