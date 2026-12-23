from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.session_bridge import startup, handoff
from scripts.thornbridge import validate_supplement, validate_checkpoint, validate_finances
from scripts.validate import read_json, ValidationError

ROOT = Path(__file__).resolve().parents[1]


class Thornbridge(unittest.TestCase):
    def test_closing_context(self):
        cp = read_json(ROOT / "archive/checkpoints/year862-day241.json")
        validate_checkpoint(ROOT, cp)
        archived = read_json(ROOT / "archive/checkpoints/year862-day277.json")
        current = ROOT / "state/checkpoint.json"

        def historic_checkpoint(path):
            return archived if path == current else read_json(path)

        with patch("scripts.session_bridge.read_json", side_effect=historic_checkpoint):
            view = startup(ROOT, scene=True)
            text = handoff(ROOT)
        register = read_json(ROOT / "state/session4.json")
        compact = {key: register[key] for key in ("contract", "horses", "vehicles", "verification")}
        compact["close"] = archived["provenance"]["session4"]
        self.assertEqual(view["session4"], compact)
        self.assertNotIn("Northern Veil", str(view["session4"]))
        self.assertEqual(view["persona"], "Duskiel")
        self.assertIn("public rank E", text)
        self.assertIn("The Ashen Mile", text)
        self.assertEqual(read_json(ROOT / "state/session3.json")["research"]["mental"]["subjective_minutes"], 24*10)
        cp["time"] = "22:31"
        with self.assertRaises(ValidationError):
            validate_checkpoint(ROOT, cp)

    def test_cash_isolation(self):
        cp = read_json(ROOT / "archive/checkpoints/year862-day241.json")
        ledger = read_json(ROOT / "archive/checkpoints/year862-day241-finance-ledger.json")
        validate_finances(ROOT, cp, ledger)
        for key, value in [("golden_crown_currency", 2275500+371500), ("distribution", 18100),
                           ("unearned", 0), ("allocation_parent", None)]:
            with self.subTest(key=key), self.assertRaises(ValidationError):
                altered = deepcopy(ledger)
                altered["session3_reports_cp"][key] = value
                validate_finances(ROOT, cp, altered)
        ledger["transactions"].append(ledger["transactions"][-1])
        with self.assertRaises(ValidationError):
            validate_finances(ROOT, cp, ledger)

    def test_purse_evidence(self):
        from scripts.thornbridge import reconcile_purse
        audit = read_json(ROOT / "state/session3-purse.json")
        result = reconcile_purse(audit, 165647, 155743)
        self.assertEqual(result["identified_change_cp"] + result["unexplained_cp"], -9904)
        self.assertEqual(sum(bool(p["residual_cp"]) for p in audit["periods"]), 6)
        final = audit["periods"][-1]["evidence"]
        final.append(final[0])
        with self.assertRaises(ValidationError):
            reconcile_purse(audit, 165647, 155743)

    def test_unsupported_changes(self):
        baseline = read_json(ROOT / "state/session3.json")
        for path, value in [
            ("construction.encore.demonstrated_mp", 50000), ("research.evening_trials.reservoir", 20),
            ("companions.after_evening_feed.meat_lb", 438), ("legion.registry.SS110", ""),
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

    def test_source_and_cash_cross_checks(self):
        rows = read_json(ROOT / "state/session3-purse.json")["periods"]
        early = [e["cp"] for row in rows if row["balance_line"] <= 18693 for e in row["evidence"]]
        self.assertEqual(sum(x for x in early if x > 0), 269866)
        self.assertEqual(sum(x for x in early if x < 0), -50130)
        self.assertEqual([r["balance_line"] for r in rows if r["residual_cp"]],
                         [22303, 22884, 23738, 27408, 30222, 76844])
        self.assertEqual([e["cp"] for e in rows[-4]["evidence"]], [3000, -1790, -180, 500])
        data = read_json(ROOT / "state/session3.json")
        self.assertEqual(sum(x["received_cp"] for x in data["atlas"]["sold"]), 11200)
        self.assertEqual(data["relationships"]["medical_hall_hp"], [19, 17])
        self.assertEqual(len(data["affiliations"]["training_rolls"]), 6)
        self.assertFalse(data["research"]["historical_trials_only"]["sustained"])
        self.assertEqual(len(set(event["transcript_line"] for event in data["events"])), 28)
        self.assertEqual(len(data["transcript"]["replacement_markers"]), 14)
