"""Exercise inventory transitions without writing campaign records."""
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
from shutil import copyfile
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from scripts.campaign_context import build_context
from scripts.inventory import Change, Container, Inventory, Item, apply, contents_load, item_index, stage
from scripts.inventory_context import validate_inventory
from scripts.logistics import ManifestLine, manifest_status, preservation_review, reconcile_inventory, succession_review
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
RULE = "entities/items/sovereign-infinite-vault-i.md"
STAMP = {"year": 862, "day": 117, "time": "21:00"}


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.item = Item("wood", "timber", "lb", 5, "owner", "carrier", weight_each=1,
                         volume_each=Fraction(1, 4), living=False)
        self.unique = Item("instrument", "unique-instrument", "item", 1, "bard", unique=True,
                           integrity=97, maximum_integrity=100, living=False)
        self.inventory = Inventory((self.item, self.unique),
                                   (Container("cart", 25, 5), Container("bag", 30, 10, False, False)))
        self.context = dict(authorized_play=True, resolved=True, verified_evidence={RULE},
                            authorized_items={"wood", "stack", "instrument", "fodder"},
                            reachable_items={"wood", "stack", "instrument"}, reachable_containers={"cart", "bag"})

    def staged(self, *changes, **overrides):
        args = dict(inventory_id="fixture", event_id="outcome", sequence=1, at=STAMP,
                    evidence=(RULE,), context=self.context)
        return stage(self.inventory, changes=changes, **(args | overrides))

    def test_custody_transfer_and_replay(self):
        after = replace(self.item, custodian="recipient", container="cart")
        receipt = self.staged(Change("loan", "wood", after))
        result = apply(self.inventory, receipt)
        self.assertEqual(result.items[0], after)
        self.assertEqual(result.items[0].owner, "owner")
        with self.assertRaises(ValidationError):
            apply(result, receipt)
        with self.assertRaises(ValidationError):
            self.staged(Change("loan", "wood", replace(after, owner="recipient")))

    def test_bulk_split_and_blocked_debit(self):
        smaller = replace(self.item, quantity=3)
        stack = replace(self.item, item_id="stack", quantity=2, container="cart")
        actual = self.staged(Change("split-out", "wood", smaller), Change("split-in", "stack", stack, "wood"))
        self.assertEqual(sum(i.quantity for i in actual.after if i.definition_id == "timber"), 5)
        for invalid in (replace(stack, quantity=3), replace(stack, unit="kg"), replace(stack, owner="other")):
            with self.assertRaises(ValidationError):
                self.staged(Change("split-out", "wood", smaller), Change("split-in", "stack", invalid, "wood"))
        with self.assertRaises(ValidationError):
            self.staged(Change("consume", "wood", replace(self.item, quantity=-1)))

    def test_unknown_and_unique_items(self):
        unknown = replace(self.item, quantity=None, quantity_precision="unknown")
        self.inventory = replace(self.inventory, items=(unknown, self.unique))
        with self.assertRaises(ValidationError):
            self.staged(Change("consume", "wood", replace(unknown, quantity=1, quantity_precision="exact")))
        result = self.staged(Change("move", "wood", replace(unknown, custodian="recipient")))
        self.assertIsNone(result.after[0].quantity)
        with self.assertRaisesRegex(ValidationError, "duplicate unique"):
            item_index((self.unique, replace(self.unique, item_id="copy", unique=False)))

    def test_weight_and_volume_independent(self):
        overloaded = replace(self.item, volume_each=2, container="cart")
        self.inventory = replace(self.inventory, items=(replace(overloaded, container=None), self.unique))
        with self.assertRaisesRegex(ValidationError, "capacity"):
            self.staged(Change("load", "wood", overloaded))
        self.assertEqual(contents_load((overloaded,), self.inventory.containers, "cart"), (5, 10))

    def test_magic_nesting_and_unknown_weight(self):
        bag = Item("bag", "bag-definition", "item", 1, "owner", container="cart",
                   weight_each=1, volume_each=1, living=False)
        load = replace(self.item, container="bag")
        self.assertEqual(contents_load((bag, load), self.inventory.containers, "cart"), (1, 1))
        with self.assertRaisesRegex(ValidationError, "recursive"):
            contents_load((replace(bag, container="bag"),), self.inventory.containers, "bag")
        self.inventory = replace(self.inventory, items=(replace(self.item, living=True), self.unique))
        with self.assertRaisesRegex(ValidationError, "prohibited"):
            self.staged(Change("load", "wood", replace(self.inventory.items[0], container="bag")))
        self.inventory = replace(self.inventory, items=(replace(self.item, weight_each=None), self.unique))
        with self.assertRaisesRegex(ValidationError, "unresolved fit"):
            self.staged(Change("load", "wood", replace(self.inventory.items[0], container="cart")))

    def test_payment_and_production_evidence(self):
        sale = Change("sale", "wood", replace(self.item, owner="recipient"))
        for override in ({}, {"title_authority": {"wood"}}, {"verified_financial_ids": {"pay"}}):
            with self.assertRaises(ValidationError):
                self.staged(sale, financial_ids=("pay",), context=self.context | override)
        actual = self.staged(sale, financial_ids=("pay",),
            context=self.context | {"verified_financial_ids": {"pay"}, "title_authority": {"wood"}})
        self.assertEqual((actual.after[0].owner, actual.after[0].custodian), ("recipient", "carrier"))
        output = Item("fodder", "fodder-definition", "bundle", 1, "owner", living=False)
        changes = (Change("process-input", "wood", replace(self.item, quantity=4)), Change("produce", "fodder", output))
        with self.assertRaises(ValidationError):
            self.staged(*changes)
        work = self.context | {"verified_work": True, "verified_acquisitions": {"fodder"}}
        self.assertEqual(len(self.staged(*changes, context=work).after), 3)
        recovered = self.staged(Change("recover", "fodder", output),
                               context=work | {"verified_recovery": {"fodder": "verified-site-lot"}})
        self.inventory = apply(self.inventory, recovered)
        with self.assertRaisesRegex(ValidationError, "recovery claim already recorded"):
            self.staged(Change("recover", "stack", replace(output, item_id="stack")),
                        event_id="other-event", inventory_id="other-receipt", sequence=2,
                        context=work | {"verified_recovery": {"stack": "verified-site-lot"}})

    def test_damage_and_equipping_are_separate(self):
        damage = Change("damage", "instrument", replace(self.unique, integrity=96))
        gear = Change("equip", "instrument", replace(self.unique, equipped=True))
        with self.assertRaises(ValidationError):
            self.staged(damage)
        with self.assertRaises(ValidationError):
            self.staged(gear)
        outcome = self.staged(damage, context=self.context | {"verified_condition": {"instrument"}})
        self.assertEqual((outcome.after[1].integrity, outcome.after[1].equipped), (96, False))

    def test_manifest_preservation_and_mortality(self):
        manifest = ManifestLine("wood", "owner", "lb", 5, 2, 0, "carrier")
        self.assertEqual(manifest_status([manifest], {"wood": self.item}), {"wood": 3})
        self.assertEqual(manifest_status([replace(manifest, lost=None)], {"wood": self.item}), {"wood": None})
        with self.assertRaises(ValidationError):
            manifest_status([replace(manifest, owner="carrier")], {"wood": self.item})
        self.assertEqual(preservation_review(STAMP, STAMP), "conditions-unverified")
        as_of = STAMP | {"time": "21:20"}
        self.assertEqual(preservation_review(STAMP, as_of, source_rule=RULE, threshold_minutes=20,
                         verified_rules={RULE}, verified_environment=True), "review-due")
        with self.assertRaises(ValidationError):
            succession_review(death_ref="report", evidence_status="missing", custody_evidence=())
        self.assertEqual(succession_review(death_ref="report", evidence_status="confirmed-dead", custody_evidence=())
                         ["custody_evidence"], ())

    def test_registry_conceals_other_loadouts_and_preserves_checkpoint(self):
        validate_inventory(ROOT)
        panels = ("equipped-gear", "magical-storage", "books-and-research")
        venom = build_context(ROOT, "venom", ("inventory",), observer="player", inventory_panels=panels)
        self.assertNotIn("last-encore", str(venom))
        self.assertNotIn("infinite-vault", str(venom))
        self.assertIn("whisperfang", str(venom))
        npc = build_context(ROOT, "venom", ("inventory",), observer="shopkeeper", inventory_panels=panels)
        self.assertEqual(npc["inventory"], {})
        self.assertEqual(venom["scene"], {"date": "Year 862 Day 241", "time": "22:30",
                        "location": "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "status": "ENDED"})


    def test_shared_event_verifies_owner_batch_and_historical_replay(self):
        receipt = self.staged(Change("move", "wood", replace(self.item, container="cart")))
        baseline = read_json(ROOT / "state/events/registry.json")["events"][0]
        owner_path = "entities/items/last-encore.md"
        opening = b"previous evidence\n"
        anchor = b"<!-- inventory-transaction: fixture -->\n"
        closing = opening + anchor
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                         "state/relationships/registry.json", "state/characters/access.json", RULE):
                (root / path).parent.mkdir(exist_ok=True, parents=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root / path)
            (root / owner_path).write_bytes(closing)
            previous = {"schema_version": 1, "events": []}

            def check_with_opening(original):
                event = baseline | dict(event_id=receipt.event_id, event_type="inventory-transfer",
                    originating_system="inventory", chronological_sequence=1, session_id="synthetic",
                    source_refs=[RULE], visibility="gm-restricted", reconciliation_status="staged",
                    inventory_transaction_refs=[{"path": owner_path, "id": receipt.inventory_id}],
                    state_changes=[{"owner_path": owner_path, "domain": "inventory", "claim_id": "change-lot",
                                    "before_sha256": sha256(original).hexdigest(),
                                    "after_sha256": sha256(closing).hexdigest()}])
                candidate = {"schema_version": 1, "events": [event]}
                return reconcile_inventory(root, self.inventory, receipt, candidate, previous=previous,
                                           old_file=lambda path: original if path == owner_path else (root / path).read_bytes())

            self.assertEqual(check_with_opening(opening).items[0].container, "cart")
            with self.assertRaisesRegex(ValidationError, "previously reconciled"):
                check_with_opening(anchor)
