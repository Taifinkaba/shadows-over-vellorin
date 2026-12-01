"""Validate the Year 860 Equilibrium closing state and cash window."""

if __package__:
    from . import session_beyond
    from .session_confluence import owner_data
    from .validate import WORLDROOT_SOURCE, copper, read_json, require
else:
    import session_beyond
    from session_confluence import owner_data
    from validate import WORLDROOT_SOURCE, copper, read_json, require

PRIOR = 'archive/checkpoints/year859-day74'
ENDPOINT = ('Year 860 Day 60', '16:45', 'Worldroot — Equilibrium Sanctuary', 'ENDED')
POSTINGS = {
    'frontier-development': -4800000,
    'godforge-development': -12600000,
    'eclipse-i-construction': -7200000,
    'apex-godforge': -20000000,
    'year859-festival-revenue': 15344000,
    'year859-festival-expenses': -6380000,
    'ascension-program': -29400000,
    'gravity-skyfleet': -7400000,
}


def validate_checkpoint(root, state):
    prior = read_json(root / (PRIOR + '.json'))
    session_beyond.validate_checkpoint(root, prior)
    require(tuple(state[k] for k in ('date', 'time', 'location', 'status')) == ENDPOINT,
            'Worldroot: closing scene differs')
    require(state['theron'] == dict(prior['theron'], level=15, hp=148, hp_max=148, mp=1200,
                                   mp_max=1200, defense=52, con=22, int=26)
            and state['world'] == prior['world'] and state['custody'] == prior['custody'],
            'Worldroot: character or carried world facts differ')
    pools = {ident: dict(current=n, max=n) for ident, n in (
        ('sovereign-eclipse', 60000), ('black-runeblade', 3000),
        ('white-runeblade', 3000), ('sovereign-infinite-vault-i', 20000))}
    pools['sovereign-heart-ii'] = dict(current=None, max=250)
    require(state['resources'] == dict(prior['resources'], equipped_defense=186,
            staff_mp=60000, staff_mp_max=60000, aux_mana=pools,
            equipped_defense_contributions={'sovereign-regalia-viii': 134}),
            'Worldroot: independent resources, defense or locks differ')
    evidence = state['provenance']
    require(evidence['historical_checkpoint_ref'] == PRIOR + '.json'
            and evidence['adoption_source_ref'] == WORLDROOT_SOURCE
            and evidence['conditional_defense'] is None
            and evidence['current_equipment'] == dict(status='CERTIFIED LISTED CONFIGURATION',
                evidence_ref=WORLDROOT_SOURCE, night_sovereign_carried_not_equipped=None)
            and evidence['worldroot'] == dict(living_transit_completed=True,
                trials_completed=['guardian', 'reflection', 'equilibrium'], grimoires_copied=12,
                stage_one_awakened=True, transformed=False, suppression_active=True, next_operation=None,
                physical_condition='Excellent', mental_condition='Excellent')
            and evidence['boundary'] == dict(crossed=True, original_side_return_completed=True, protective_anchors=7)
            and evidence['mp_bridge']['recovery_events'] == [],
            'Worldroot: played accomplishments or closing mode differs')
    spells = owner_data(root, 'entities/mechanics/guardian-reflection-magic.md', 'ancient-spell-registry')
    require(set(spells) == {'Guardian Magic', 'Reflection Magic'} and all(
        len(school) == 8 and all(type(spell['personal_mp']) is int and spell['personal_mp'] > 0
                                and spell['mastery'] in {'3/5', '4/5', '5/5'}
                                for spell in school.values())
        for school in spells.values()), 'Worldroot: ancient magic registry differs')


def validate_finances(root, state, ledger, *, academy=None):
    prior = read_json(root / (PRIOR + '-finance-ledger.json'))
    prior_academy = read_json(root / (PRIOR + '-dsi-finance-ledger.json'))
    session_beyond.validate_finances(root, read_json(root / (PRIOR + '.json')), prior, academy=prior_academy)
    rows = ledger['transactions']
    historical = prior['transactions']
    recent = rows[len(historical):]
    require(ledger['schema_version'] == 13 and ledger['source'] == WORLDROOT_SOURCE
            and ledger['previous_ledger_ref'] == PRIOR + '-finance-ledger.json'
            and rows[:len(historical)] == historical and len({row['id'] for row in rows}) == len(rows),
            'Worldroot: finance authority or transaction history differs')
    require(len(recent) == len(POSTINGS)
            and {row['category']: row['cash_effect_cp'] for row in recent} == POSTINGS
            and all(row['amount_cp'] == abs(row['cash_effect_cp']) and row['source_ref'] == WORLDROOT_SOURCE
                    and row['date'] is None and row['account_id'] is None and row['advance'] is False
                    and (row['kind'], row['status'], row['direction']) ==
                    (('revenue', 'received', 'inflow') if row['cash_effect_cp'] > 0 else ('expense', 'paid', 'outflow'))
                    for row in recent), 'Worldroot: reconciled postings differ')
    opening = prior['controlled_cash']['total_cp']
    closing = opening + sum(POSTINGS.values())
    scene = dict(zip(('date', 'time', 'location', 'session_status'), ENDPOINT), annual_day=60, season=None)
    require(ledger['bridge'] == dict(opening_cp=opening, closing_cp=closing, net_change_cp=closing-opening)
            and ledger['as_of'] == scene
            and ledger['endpoint'] == dict(prior['endpoint'], as_of=scene, total_cp=closing, source_ref=WORLDROOT_SOURCE)
            and ledger['controlled_cash'] == dict(total_cp=closing, accounts=[], allocation_status=state['money']['allocation_status'])
            and copper(state['money']['total_gp_sp'], 'Worldroot domestic cash') == closing,
            'Worldroot: closing treasury differs')
    reserve, commitment, purse = 14550000, 2000000, 151000
    free = closing - reserve - commitment
    require(ledger['year860_domestic_allocations_cp'] == dict(protected_reserves=reserve,
            healing_springs_commitment=commitment, uncommitted_including_purse=free,
            personal_purse=purse, uncommitted_excluding_purse=free-purse)
            and ledger['year860_internal_transfers'] == [
                dict(id=f'year859-{winner}-champion-prize', amount_cp=10000, cash_effect_cp=0)
                for winner in ('dragon', 'adventurer')]
            and ledger['year860_foreign_account'] == dict(prior['year859_foreign_account'], latest_settlement_verified=False)
            and state['context']['academy'] == read_json(root / (PRIOR + '.json'))['context']['academy']
            and (read_json(root / 'state/dsi-finance-ledger.json') if academy is None else academy) == read_json(root / (PRIOR + '-dsi-finance-ledger.json')),
            'Worldroot: earmarks, prize transfers or independent holdings differ')
    costs = ledger['year860_cost_breakdowns_cp']
    require(set(costs) == {'eclipse-i-construction', 'apex-godforge', 'ascension-program', 'gravity-skyfleet'}
            and all(sum(items.values()) == -POSTINGS[project] for project, items in costs.items()),
            'Worldroot: equipment cost breakdown differs')
    festival = owner_data(root, 'entities/mechanics/grand-festival-of-dragons-year859.md', 'festival-accounts')
    require(sum(festival['revenue_cp'].values()) == 15344000
            and sum(festival['external_expenses_cp'].values()) == 6380000
            and festival['net_cp'] == 8964000 and festival['internal_prizes_cp'] == 20000,
            'Worldroot: festival accounting differs')
