from case_support import isolated_case
"""Current checkpoint and mutation tests for one-time estate reconstruction."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.validate import ValidationError, validate, validate_finance_ledger, validate_state

ROOT = Path(__file__).resolve().parents[2]


class Day137Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vellorin-day137-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('entities', 'archive', 'state', 'changes', 'docs', 'governance'):
            shutil.copytree(ROOT/name, self.root/name)
        shutil.copy2(ROOT/'index.json', self.root/'index.json')
        shutil.copy2(ROOT / "tests/fixtures/day117-events.json", self.root / "state/events/registry.json")
        shutil.copy2(ROOT/'archive/checkpoints/year848-day137-0930.json', self.root/'state/checkpoint.json')
        shutil.copy2(ROOT/'archive/checkpoints/year848-day137-finance-ledger.json', self.root/'state/finance-ledger.json')
        import yaml
        from scripts.validate import frontmatter
        historical = json.loads((ROOT/'archive/checkpoints/year848-day137-entity-values.json').read_text())
        for ident, values in historical.items():
            path = next((self.root/'entities').rglob(ident+'.md'))
            meta = frontmatter(path)
            body = path.read_text().split('---', 2)[2]
            meta['checkpoint_values'] = values
            path.write_text('---\n'+yaml.safe_dump(meta, sort_keys=False)+'---'+body)
        self.state = json.loads((self.root/'state/checkpoint.json').read_text())
        self.ledger = json.loads((self.root/'state/finance-ledger.json').read_text())

    def invalid_ledger(self, edit, message):
        edit(self.ledger)
        (self.root/'state/finance-ledger.json').write_text(json.dumps(self.ledger))
        with self.assertRaisesRegex(ValidationError, message):
            validate_finance_ledger(self.root, self.state)


    def test_causality_and_continuity_1(self):
        with self.subTest(case='test_no_automatic_future_income'), isolated_case(self):
            self.invalid_ledger(lambda l:l['operating_reconstruction'].update(automatic_future_awards=True),'automatic future')
        with self.subTest(case='test_missing_ledger_field_reports_validation_error'), isolated_case(self):
            self.invalid_ledger(lambda l:l.pop('controlled_cash'), 'expected keys')
        with self.subTest(case='test_no_fabricated_historical_adjustment'), isolated_case(self):
            self.invalid_ledger(lambda l:l['historical_discrepancies'][0].update(current_cash_adjustment_cp=12800),'without adjustment')
        with self.subTest(case='test_checkpoint_total_must_match_ledger'), isolated_case(self):
            self.state['money']['total_gp_sp']='1162gp 9sp'
            with self.assertRaisesRegex(ValidationError,'account total'):
                validate_finance_ledger(self.root,self.state)

    def test_contracts_and_schema_2(self):
        with self.subTest(case='test_repeat_distribution_rejected'), isolated_case(self):
            self.invalid_ledger(lambda l:l['distributions'].update(application_count=2),'apply once')
        with self.subTest(case='test_wrong_percentage_rejected'), isolated_case(self):
            self.invalid_ledger(lambda l:l['distributions']['allocations'][0].update(percent=24),'allocation amount')
        with self.subTest(case='test_excluded_property_flag_checked'), isolated_case(self):
            self.invalid_ledger(lambda l:l['excluded_property'][0].update(included_in_controlled_cash=True),'excluded property')
        with self.subTest(case='test_land_cannot_be_deducted_again'), isolated_case(self):
            self.invalid_ledger(lambda l:l['assets_deposits_liabilities']['land_purchase'].update(current_deduction_cp=25200),'already paid')
        with self.subTest(case='test_estimate_is_not_invoice'), isolated_case(self):
            self.invalid_ledger(lambda l:l['assets_deposits_liabilities']['night_sovereign'].update(current_payable=True),'not payables')

    def test_contracts_and_schema_and_identity_and_resources_3(self):
        with self.subTest(case='test_custody_counts_checked'), isolated_case(self):
            self.state['custody']['released']=3
            with self.assertRaisesRegex(ValidationError,'review counts'):
                validate_state(self.state)
        with self.subTest(case='test_duplicate_historical_account_rejected'), isolated_case(self):
            self.invalid_ledger(lambda l:l['controlled_cash']['accounts'].append(copy.deepcopy(l['controlled_cash']['accounts'][0])),'duplicate cash account')
        with self.subTest(case='test_locks_and_finite_resources'), isolated_case(self):
            for field, value in [('chronos_eye_locked',False),('dragon_slayer_locked',False),('staff_mp',181),('wagon_mp',61)]:
                with self.subTest(field=field):
                    state=copy.deepcopy(self.state);state['resources'][field]=value
                    with self.assertRaisesRegex(ValidationError,'locked|exceeds'):
                        validate_state(state)
        with self.subTest(case='test_excluded_money_cannot_inflate_cash'), isolated_case(self):
            self.invalid_ledger(lambda l:l['controlled_cash']['accounts'][0].update(balance_cp=5524),'account total')
        with self.subTest(case='test_merchant_gross_cannot_be_estate_commission'), isolated_case(self):
            self.invalid_ledger(lambda l:l['operating_reconstruction']['revenue_cp_per_period'].update(merchant_commissions=25000),'merchant commission')

    def test_resources_4(self):
        with self.subTest(case='test_revenue_category_omission_rejected'), isolated_case(self):
            self.invalid_ledger(lambda l:l['operating_reconstruction']['revenue_cp_per_period'].pop('bakery'),'revenue categories')
        with self.subTest(case='test_expense_total_checked'), isolated_case(self):
            self.invalid_ledger(lambda l:l['operating_reconstruction']['expenses_cp_per_period'].update(staff_wages=0),'expense sum')
        with self.subTest(case='test_fractional_or_boolean_copper_rejected'), isolated_case(self):
            for amount in (4600.0,True):
                with self.subTest(amount=amount):
                    self.invalid_ledger(lambda l:l['controlled_cash']['accounts'][0].update(balance_cp=amount),'integer')
        with self.subTest(case='test_expenses_cannot_be_deducted_twice'), isolated_case(self):
            self.invalid_ledger(lambda l:l['expense_history']['events'].append(dict(delta_cp=-1900,balance_cp=101590)),'repeated expense')
        with self.subTest(case='test_no_invented_mana_history'), isolated_case(self):
            self.state['context'].update(recent_mp_costs={'Imagined cast':10},mp_before_recent_casts=400)
            with self.assertRaisesRegex(ValidationError,'unverified'):
                validate_state(self.state)
