"""Validate the adopted Year 860 close and its dated independent reports."""

if __package__:
    from . import session_worldroot
    from .validate import ETERNAL_LEGACY_SOURCE, copper, read_json, require
else:
    import session_worldroot
    from validate import ETERNAL_LEGACY_SOURCE, copper, read_json, require


PRIOR = 'archive/checkpoints/year860-day60'
CLOSE = 'archive/checkpoints/year860-day365'
DATE = 'Year 860 Day 365'
LOCATION = "Ashvale Grand Arena, Theron's Commercial Estate"
CASH_CP = 55_868_800
POOLS = {
    'sovereign-eclipse': 100_000,
    'black-runeblade': 8_000,
    'white-runeblade': 8_000,
    'sovereign-infinite-vault-i': 40_000,
}
SETTLEMENT = {
    'ordinary-operating-surplus': 1_240_000,
    'botanical-surplus': 580_000,
    'corrected-festival-profit': 19_320_000,
    'arena-modernization': -2_800_000,
    'companion-equipment': -240_000,
    'celestial-ark-final-payment': -400_000,
    'farewell-supplies': -60_000,
}
EARLIER_POSTINGS = {
    'homecoming-feast': -31_500,
    'approved-operating-reconstruction': 2_865_000,
    'grand-banquet': -95_000,
    'guild-contract-net': 4_600_000,
}


def validate_checkpoint(root, state):
    prior = read_json(root / (PRIOR + '.json'))
    session_worldroot.validate_checkpoint(root, prior)
    require(state == read_json(root / (CLOSE + '.json')), 'Eternal Legacy: checkpoint archive differs')
    require((state['date'], state['time'], state['location'], state['status']) ==
            (DATE, '23:58', LOCATION, 'ENDED'), 'Eternal Legacy: closing scene differs')
    require(state['theron'] == dict(prior['theron'], hp=5426, hp_max=5426, mp=7180, mp_max=7180,
                                   level=16, str=33, dex=33, con=38, int=33, wis=30, cha=21),
            'Eternal Legacy: player values differ')
    resources = state['resources']
    require(resources['staff_mp'] == resources['staff_mp_max'] == 100_000
            and all(resources['aux_mana'][ident] == dict(current=amount, max=amount)
                    for ident, amount in POOLS.items())
            and resources['equipped_defense'] == state['theron']['defense'] + 185 == 237
            and resources['equipped_defense_contributions'] == {'blackscale-sovereign-regalia': 185}
            and resources['chronos_eye_locked'] is False and resources['dragon_slayer_locked'] is True,
            'Eternal Legacy: independent reservoirs, defense or unlocks differ')
    require(state['world'] == prior['world'] and state['custody'] == prior['custody']
            and state['context']['companions_present'] == []
            and state['provenance']['historical_checkpoint_ref'] == PRIOR + '.json'
            and state['provenance']['adoption_source_ref'] == ETERNAL_LEGACY_SOURCE
            and state['provenance']['year860_close'] == dict(
                armor_buffer=2500, armor_buffer_max=2500, transformed=False, suppression_active=True,
                chronos_eye_active=False, celestial_blessing_stage=5, original_runeblade_stage=3,
                equipment_integration_mastery=3, next_operation=None),
            'Eternal Legacy: closing modes or carried world facts differ')


def validate_finances(root, state, ledger):
    prior = read_json(root / (PRIOR + '-finance-ledger.json'))
    prior_dsi = read_json(root / (PRIOR + '-dsi-finance-ledger.json'))
    session_worldroot.validate_finances(root, read_json(root / (PRIOR + '.json')), prior, academy=prior_dsi)
    require(ledger == read_json(root / (CLOSE + '-finance-ledger.json')), 'Eternal Legacy: finance archive differs')
    rows = ledger['transactions']
    history = prior['transactions']
    recent = rows[len(history):]
    require(ledger['schema_version'] == 14 and ledger['source'] == ETERNAL_LEGACY_SOURCE
            and ledger['previous_ledger_ref'] == PRIOR + '-finance-ledger.json'
            and rows[:len(history)] == history
            and len({row['id'] for row in rows}) == len(rows), 'Eternal Legacy: changed history or duplicate posting')
    expected = EARLIER_POSTINGS | SETTLEMENT
    require(len(recent) == len(expected)
            and {row['category']: row['cash_effect_cp'] for row in recent} == expected
            and all(row['id'] == 'year860-' + row['category']
                    and row['amount_cp'] == abs(row['cash_effect_cp'])
                    and row['source_ref'] == ETERNAL_LEGACY_SOURCE and row['account_id'] is None
                    and row['advance'] is False for row in recent),
            'Eternal Legacy: adopted postings differ')
    require(ledger['year860_closing_settlement_ids'] == ['year860-' + ident for ident in SETTLEMENT]
            and ledger['year860_milestones_cp']['326'] + sum(SETTLEMENT.values()) == CASH_CP
            and prior['controlled_cash']['total_cp'] + sum(EARLIER_POSTINGS.values())
            + ledger['year860_unitemized_pre_settlement_change_cp'] == ledger['year860_milestones_cp']['326'],
            'Eternal Legacy: settlement or unitemized bridge differs')
    opening = prior['controlled_cash']['total_cp']
    scene = dict(date=DATE, time='23:58', location=LOCATION, session_status='ENDED', annual_day=365, season=None)
    require(ledger['as_of'] == scene and ledger['endpoint']['as_of'] == scene
            and ledger['endpoint']['total_cp'] == ledger['controlled_cash']['total_cp']
            == copper(state['money']['total_gp_sp'], 'Eternal Legacy cash') == CASH_CP
            and ledger['bridge'] == dict(opening_cp=opening, closing_cp=CASH_CP, net_change_cp=CASH_CP-opening),
            'Eternal Legacy: treasury checkpoint differs')
    allocation = ledger['year860_domestic_allocations_cp']
    require(allocation == dict(protected_reserves=14_550_000, healing_springs_commitment=2_000_000,
                              uncommitted_including_purse=39_318_800, personal_purse=151_000,
                              uncommitted_excluding_purse=39_167_800)
            and sum(allocation[key] for key in ('protected_reserves', 'healing_springs_commitment',
                                                'personal_purse', 'uncommitted_excluding_purse')) == CASH_CP
            and ledger['year860_development_close_cp'] == dict(committed=37_700_000, disbursed=37_700_000,
                                                              outstanding=0, protected_draw=0)
            and ledger['commitments']['expansion_outstanding_cp'] == 0
            and ledger['automatic_future_income'] is False,
            'Eternal Legacy: earmarks, commitment or income differs')
    festival = ledger['year860_festival_cp']
    counts, prices = festival['admissions_by_class'], festival['prices_cp']
    receipts = sum(count * price for count, price in zip(counts, prices, strict=True))
    receipts += festival['finals_supplements'] * festival['finals_price_cp']
    receipts += sum(festival[key] for key in ('merchant_share_cp', 'hospitality_cp', 'concessions_cp'))
    require(counts == [15000, 6400, 2500, 3000, 1200, 500] and sum(counts) == 28_600
            and prices == [500, 1000, 2000, 1000, 2000, 3000] and festival['finals_supplements'] == 1800
            and receipts == festival['receipts_cp'] == 31_420_000
            and receipts - festival['expenses_cp'] == festival['net_cp'] == SETTLEMENT['corrected-festival-profit']
            and festival['correction_already_included_cp'] == 5_600_000,
            'Eternal Legacy: corrected festival receipts or net differ')
    academy = read_json(root / 'state/dsi-finance-ledger.json')
    require(academy == read_json(root / (CLOSE + '-dsi-finance-ledger.json'))
            and academy == dict(prior_dsi, previous_ledger_ref=PRIOR + '-dsi-finance-ledger.json',
                                prospective_tithe_percent=25, year860_day326_report=dict(
                                    date='Year 860 Day 326', academy_cp=7_852_250, students_cp=37_463_050,
                                    students=144, guild_adventurers=109, initiated_dragon_slayers=13,
                                    tithe_percent=25, included_in_party_total=False,
                                    year_end_settlement_verified=False, source_ref=ETERNAL_LEGACY_SOURCE))
            and copper(state['context']['academy']['latest_reported_cash_gp_sp'], 'DSI cash') == 7_852_250,
            'Eternal Legacy: DSI report or separate ownership differs')
