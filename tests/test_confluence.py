from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import unittest

from scripts import confluence_mechanics as mechanics
from scripts import session_confluence
from scripts.validate import ValidationError, read_json, validate

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT / 'archive/checkpoints'


class ConfluenceTests(unittest.TestCase):
    def test_checkpoint_finances_and_current_registries(self):
        self.assertIn('checkpoint valid', validate(ROOT))
        state = read_json(PRIOR/'year857-day173.json')
        for mutation in (
            lambda s: s.update(time='20:16'),
            lambda s: s['theron'].update(int=22),
            lambda s: s['resources']['aux_mana']['white-runeblade'].update(max=300),
            lambda s: s['resources']['equipped_defense_contributions'].update({'night-sovereign':4}),
            lambda s: s['resources'].update(chronos_eye_locked=False),
        ):
            invalid = deepcopy(state)
            mutation(invalid)
            with self.assertRaises(ValidationError):
                session_confluence.validate_checkpoint(ROOT, invalid, historical=True)
        ledger = read_json(PRIOR/'year857-day173-finance-ledger.json')
        ledger['transactions'].append(ledger['transactions'][-1])
        with self.assertRaisesRegex(ValidationError, 'duplicate transaction'):
            session_confluence.validate_finances(ROOT, state, ledger, academy=read_json(PRIOR/'year857-day173-dsi-finance-ledger.json'))

    def test_recovery_requires_elapsed_time_and_ambient_supply(self):
        self.assertEqual(mechanics.elapsed_mana(0,460,0,1000), 0)
        self.assertEqual(mechanics.elapsed_mana(100,460,0.5,100), 27)
        self.assertEqual(mechanics.elapsed_mana(450,460,10,1000), 10)
        self.assertEqual(mechanics.elapsed_mana(0,460,10,18), 18)

    def test_mana_transfer_conserves_energy_and_keeps_a_safety_floor(self):
        source, target, moved = mechanics.transfer_mana(100,5950,6000,60,20)
        self.assertEqual((source,target,moved), (50,6000,50))
        self.assertEqual(source+target,6050)
        self.assertEqual(mechanics.transfer_mana(30,100,6000,60,20), (20,110,10))

    def test_form_wounds_persist_and_defensive_layers_apply_once(self):
        wounds = 120
        self.assertEqual(mechanics.transformed_health(108,wounds,100), (96,216))
        self.assertEqual(mechanics.transformed_health(108,wounds), (0,108))
        self.assertEqual(mechanics.transformed_health(108,wounds,100), (96,216))
        self.assertEqual(mechanics.damage_after_barriers(80,[30,25],65), (9,[30,25]))
        self.assertEqual(mechanics.damage_after_barriers(20,[30,25],65), (0,[20,0]))
        with self.assertRaises(ValueError):
            mechanics.strike_elemental_bonus(['Rimebrand',"Guardian's Fang"])

    def test_nutrition_uses_calibrated_exertion_without_mana(self):
        self.assertEqual(mechanics.nutritional_depletion(60,0.1,2.5), Fraction(15))
