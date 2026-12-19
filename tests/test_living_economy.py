"""Exercise economic events using synthetic balances only."""
from fractions import Fraction
from hashlib import sha256
import json
from shutil import copyfile
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from snapshot_helpers import current_scene

from scripts.campaign_context import build_context
from scripts.economy import copper, display
from scripts.economy_context import build_economy_context, reference_value, validate_references
from scripts.economy_reconciliation import (Account, Book, Movement, Obligation, apply, cash_report,
                                             negotiation_quote, obligation_view, quest_report, reconcile, stage,
                                             succession_review)
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]
RULE = "entities/mechanics/economy-accounting.md"


class LivingEconomyTests(unittest.TestCase):
    def setUp(self):
        self.book = Book((Account("purse", "duskiel", "cp", 500, 50),
                          Account("seller", "vendor", "cp", 200, 0),
                          Account("escrow", "custodian", "cp", 0, 0),
                          Account("foreign", "duskiel", "ac", 30, 0),
                          Account("merchant-foreign", "vendor", "ac", 50, 0)))
        self.context = dict(authorized_play=True, completed=True, counterparties={"vendor"},
                            evidence={RULE}, access={(a.account_id, d) for a in self.book.accounts for d in (-1, 1)},
                            terms={"contract"}, sale_verified=True, disposal_authorized=False,
                            verified_owners={a.account_id: a.owner_id for a in self.book.accounts})

    def receipt(self, *movements, **overrides):
        args = dict(transaction_id="test-payment", event_id="test-event", sequence=1,
                    timestamp={"year": 862, "day": 117, "time": "21:00"}, rule_refs=(RULE,),
                    counterparty="vendor", context=self.context)
        return stage(self.book, movements=movements, **(args | overrides))

    def test_cp_conversion_and_invalid_float(self):
        self.assertEqual(copper(1656, 4, 7), 165647)
        self.assertEqual(display(42420), "424 gp 2 sp 0 cp")
        with self.assertRaises(ValueError):
            self.receipt(Movement("purse", "seller", "cp", 1.0, "purchase"))

    def test_atomic_purchase_conserves_and_rejects_replay(self):
        receipt = self.receipt(Movement("purse", "seller", "cp", 100, "purchase"))
        posted = apply(self.book, receipt)
        self.assertEqual([a.balance for a in posted.accounts[:2]], [400, 300])
        self.assertEqual(cash_report(posted, "purse")["realized_expense"], 100)
        with self.assertRaisesRegex(ValueError, "stale"):
            apply(posted, receipt)
        with self.assertRaises(ValueError):
            self.receipt(Movement("purse", "seller", "cp", 100, "purchase"),
                         Movement("purse", "seller", "cp", 400, "purchase"))
        self.assertEqual(self.book.accounts[0].balance, 500)

    def test_unverified_access_and_discussion(self):
        leg = Movement("purse", "seller", "cp", 20, "purchase")
        for patch in ({"access": set()}, {"completed": False}, {"sale_verified": False},
                      {"authorized_play": False}, {"counterparties": set()}, {"verified_owners": {"purse": "wrong"}}):
            with self.assertRaises(ValueError):
                self.receipt(leg, context=self.context | patch)

    def test_escrow_deposit_and_release(self):
        reserve = apply(self.book, self.receipt(Movement("purse", "escrow", "cp", 70, "escrow-deposit", "contract")))
        self.assertEqual(cash_report(reserve, "escrow")["available"], 0)
        self.assertEqual(cash_report(reserve, "purse")["realized_expense"], 0)
        self.book = reserve
        released = self.receipt(Movement("escrow", "seller", "cp", 25, "escrow-release", "contract"),
                                event_id="release", transaction_id="release", sequence=2)
        self.assertEqual(apply(reserve, released).accounts[2].restricted, 45)
        with self.assertRaises(ValueError):
            self.receipt(Movement("escrow", "seller", "cp", 25, "escrow-release"))

    def test_loan_principal_interest_and_deposits(self):
        received = self.receipt(Movement("seller", "purse", "cp", 100, "loan-principal", "contract"),
                                Movement("purse", "seller", "cp", 10, "interest", "contract"))
        view = cash_report(apply(self.book, received), "purse")
        self.assertEqual((view["inflow"], view["realized_income"], view["realized_expense"]), (100, 0, 10))
        saved = self.receipt(Movement("purse", "escrow", "cp", 100, "security-deposit", "contract"))
        self.assertEqual(cash_report(apply(self.book, saved), "purse")["realized_expense"], 0)

    def test_exchange_rate_and_units(self):
        legs = (Movement("purse", "seller", "cp", 100, "currency-exchange"),
                Movement("merchant-foreign", "foreign", "ac", 25, "currency-exchange"))
        with self.assertRaises(ValueError):
            self.receipt(*legs)
        posted = apply(self.book, self.receipt(*legs, context=self.context | {"exchange_rate": Fraction(1, 4)}))
        self.assertEqual([a.balance for a in posted.accounts], [400, 300, 0, 55, 25])
        with self.assertRaises(ValueError):
            self.receipt(Movement("foreign", "seller", "cp", 1, "transfer"))

    def test_salvage_and_quest_profit(self):
        with self.assertRaises(ValueError):
            self.receipt(Movement("seller", "purse", "cp", 40, "salvage-proceeds"))
        summary = quest_report(promised=1800, advances=300, settlements=1100, expenses=200, commission=180)
        self.assertEqual(summary, {"received": 1400, "unpaid": 400, "net_realized": 1020})
        with self.assertRaises(ValueError):
            quest_report(promised=1800, advances=300, settlements=1800, expenses=0, commission=0)

    def test_sources_privacy_and_checkpoint(self):
        validate_references(ROOT)
        refs = read_json(ROOT / "state/economy/references.json")["accounts"]
        ledger = read_json(ROOT / "state/finance-ledger.json")
        accounts = ledger["wandering_accounts"]
        expected = [ledger["endpoint"]["total_cp"], accounts["earned-personal-purse"]["balance_cp"],
                    accounts["original-emergency-reserve"]["balance_cp"], None, None, None, None]
        self.assertEqual([reference_value(ROOT, row["authoritative_balance_ref"]) for row in refs], expected)
        accounts = [row["account_id"] for row in refs]
        for persona in ("venom", "blackscale", "theron-ashvale"):
            self.assertEqual(build_economy_context(ROOT, persona, observer="player", account_ids=accounts)["accounts"], [])
        self.assertEqual(build_economy_context(ROOT, "duskiel", observer="vendor", account_ids=accounts)["accounts"], [])
        view = build_context(ROOT, "duskiel", ("economy",), observer="player", economy_accounts=accounts, market="caelthorne")
        self.assertEqual([a["reported_balance"] for a in view["accounts"]], expected[1:3])
        self.assertEqual(view["scene"], current_scene(ROOT))

    def test_synthetic_economic_sensitivity(self):
        fixtures = [
            ("household", 0, 0, 0, 400, 0, -400), ("merchant", 1600, 0, 1000, 650, 10, 340),
            ("workshop", 2200, 0, 1800, 1200, 0, 600), ("F/E", 900, 200, 700, 400, 90, 410),
            ("party", 1800, 0, 1800, 450, 0, 1350), ("business", 2100, 0, 1700, 1800, 0, -100),
            ("estate", 9000, 0, 6000, 5500, 0, 500), ("research", 10000, 1000, 3000, 4700, 0, -700),
        ]
        for label, promise, advance, settled, spent, fee, net in fixtures:
            with self.subTest(profile=label):
                result = quest_report(promised=promise, advances=advance, settlements=settled, expenses=spent,
                                      commission=fee)
                self.assertEqual(result["net_realized"], net)


    def test_obligation_due_and_succession_are_read_only(self):
        debt = Obligation("invoice", "vendor", "duskiel", "cp", 600, (862, 117, "20:00"), "agreed", 200)
        self.assertEqual(obligation_view(debt, as_of=(862, 117, "21:00")),
                         {"status": "overdue", "outstanding": 400, "currency": "cp"})
        for status in ("missing", "presumed-dead", "death-unconfirmed"):
            with self.assertRaises(ValueError):
                succession_review(status, death_ref="history", succession_authority="deed")
        self.assertEqual(succession_review("confirmed-dead", death_ref="history", succession_authority="deed"),
                         {"death_ref": "history", "authority": "deed", "custody_refs": ()})
        self.assertEqual(debt.paid, 200)

    def test_unaccepted_merchant_quote_and_shared_event(self):
        choice = dict(request_id="request", choice="negotiate", reason_refs=["witness"], outcome=None,
                      protected_boundary=False, capability_ref=None)
        inputs = dict(player_controlled={"duskiel"}, authorized_play=True, available=True, known={"witness"})
        self.assertEqual(negotiation_quote(choice, actor="vendor", agency_inputs=inputs, quoted_amount=150),
                         {"decision": "negotiate", "quoted_amount": 150})
        self.assertFalse(self.book.receipts)
        transaction = "fixture-financial-posting"
        receipt = self.receipt(Movement("purse", "seller", "cp", 100, "transfer"), transaction_id=transaction)
        checkpoint_event = read_json(ROOT / "state/events/registry.json")["events"][0]
        ledger_path = "state/finance-ledger.json"
        before = {"transactions": []}
        after = {"transactions": [{"id": transaction, "amount_cp": 100}]}
        for original, success in ((before, True), (after, False)):
            with self.subTest(success=success), TemporaryDirectory() as folder:
                root = Path(folder)
                for path in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                             "state/relationships/registry.json", "state/characters/access.json", RULE):
                    (root / path).parent.mkdir(exist_ok=True, parents=True)
                    copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root / path)
                prior_bytes = json.dumps(original).encode()
                current_bytes = json.dumps(after | {"comment": "test"}).encode()
                (root / ledger_path).write_bytes(current_bytes)
                event = checkpoint_event | dict(event_id=receipt.event_id, event_type="financial-transaction",
                    originating_system="finance", chronological_sequence=1, session_id="fixture", source_refs=[RULE],
                    visibility="gm-restricted", reconciliation_status="staged",
                    financial_transaction_refs=[{"id": transaction, "path": ledger_path}],
                    resource_changes=[{"owner_path": ledger_path, "domain": "finance", "claim_id": "fixture-payment",
                        "before_sha256": sha256(prior_bytes).hexdigest(), "after_sha256": sha256(current_bytes).hexdigest()}])
                ledger = {"schema_version": 1, "events": [event]}
                old = lambda path: prior_bytes if path == ledger_path else (root / path).read_bytes()
                previous = {"schema_version": 1, "events": []}
                if success:
                    result = reconcile(root, self.book, receipt, ledger, previous=previous, old_file=old)
                    self.assertEqual(result.accounts[0].balance, 400)
                else:
                    with self.assertRaisesRegex(ValueError, "already posted"):
                        reconcile(root, self.book, receipt, ledger, previous=previous, old_file=old)
        self.assertEqual(self.book.accounts[0].balance, 500)
