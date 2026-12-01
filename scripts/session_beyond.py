"""Validate the approved Year 859 closing state and documented cash window."""

if __package__:
    from . import session_confluence
    from .session_confluence import owner_data
    from .validate import BEYOND_SOURCE, copper, read_json, require
else:
    import session_confluence
    from session_confluence import owner_data
    from validate import BEYOND_SOURCE, copper, read_json, require

PRIOR = 'archive/checkpoints/year857-day173'
ENDPOINT = ('Year 859 Day 74', '10:00', 'Hollow Veil Boundary, Mount Vaelspire', 'ENDED')
POSTINGS = {
    'festival-revenue': 12594000,
    'festival-external-expenses': -5180000,
    'aeromancy-grimoires': -835000,
    'infinite-vault-i': -9600000,
    'godforge': -6700000,
}


def validate_checkpoint(root, state):
    previous = read_json(root / (PRIOR + '.json'))
    session_confluence.validate_checkpoint(root, previous, historical=True)
    require(tuple(state[k] for k in ('date', 'time', 'location', 'status')) == ENDPOINT
            and state['calendar']['annual_day'] == 74, 'Beyond the Veil: closing scene differs')
    require(state['theron'] == dict(previous['theron'], level=13)
            and state['world'] == previous['world'] and state['custody'] == previous['custody'],
            'Beyond the Veil: character or historical world differs')
    require(state['resources'] == dict(
        previous['resources'], equipped_defense=90, bracers_defense_bonus=None,
        staff_mp=16000, staff_mp_max=16000, equipped_defense_contributions=None,
        aux_mana={
            'black-runeblade': dict(current=450, max=450),
            'white-runeblade': dict(current=450, max=450),
            'sovereign-heart-ii': dict(current=None, max=250),
            'sovereign-infinite-vault-i': dict(current=5000, max=5000),
        }), 'Beyond the Veil: certified defense or separate pools differ')
    evidence = state['provenance']
    boundary = dict(crossed=False, opening_established=True, local_return_anchor_tested=True,
                    cross_boundary_return_certified=False, protective_anchors=7)
    require(evidence['adoption_source_ref'] == BEYOND_SOURCE
            and evidence['historical_checkpoint_ref'] == PRIOR + '.json'
            and evidence['conditional_defense'] is None
            and evidence['boundary'] == boundary
            and evidence['mp_bridge']['recovery_events'] == []
            and evidence['day74_readings'] == dict(hp=124, mp=460, nexus_mp=16000, source_ref=BEYOND_SOURCE)
            and owner_data(root, 'entities/quests/operation-sovereign-unknown.md', 'boundary-status') == boundary,
            'Beyond the Veil: evidence or boundary status differs')
    validate_registries(root)


def validate_registries(root):
    spells = owner_data(root, 'entities/mechanics/theron-spells.md', 'air-magic-spells')
    require(len(spells) == 31 and
            [sum(s['tier'] == tier for s in spells.values()) for tier in ('basic', 'intermediate', 'advanced')] == [9, 11, 11]
            and all(type(s['effective_mp']) is int and s['effective_mp'] > 0 for s in spells.values()),
            'Beyond the Veil: approved Air Magic tariffs differ')
    flight = owner_data(root, 'entities/mechanics/independent-magical-flight.md', 'flight-certification')
    require(tuple(flight[k] for k in ('ordinary_sustained_mph', 'advanced_sustained_mph',
                                     'burst_mph', 'burst_max_seconds', 'burst_additional_mp')) == (120, 240, 360, 10, 35)
            and flight['requires_suitable_atmosphere'] is True and flight['requires_active_control'] is True,
            'Beyond the Veil: flight certification differs')
    vault = owner_data(root, 'entities/items/sovereign-infinite-vault-i.md', 'infinite-vault-specification')
    require(sum(vault['compartments_cubic_ft'].values()) == vault['volume_cubic_ft'] == 100000
            and sum(vault['paid_components_cp'].values()) == -POSTINGS['infinite-vault-i']
            and (vault['reserve_mp'], vault['capacity_mp'], vault['recharge_mp_hour'],
                 vault['instant_retrieval_mp'], vault['bulk_transfer_mp']) == (5000, 5000, 500, 5, 25)
            and vault['exact_inventory'] is None and vault['living_storage_certified'] is False
            and vault['cross_boundary_recovery_certified'] is False,
            'Beyond the Veil: finite vault specification differs')
    smith = owner_data(root, 'entities/mechanics/sovereign-godforge.md', 'godforge-expenditure')
    require(sum(smith['paid_cp'].values()) == -POSTINGS['godforge']
            and sum(smith['paid_cp'].values()) + smith['unused_contingency_cp'] == smith['authorized_cp'] == 7000000,
            'Beyond the Veil: Godforge paid cost or contingency differs')
    lineages = owner_data(root, 'entities/mechanics/draconic-lineage-codex.md', 'lineage-register')
    require(len(lineages) == 22 and
            all(row['certified_supreme_ability'] is None for row in lineages.values()),
            'Beyond the Veil: lineage roster or certification differs')


def validate_finances(root, state, ledger, *, academy=None):
    prev = read_json(root / (PRIOR + '-finance-ledger.json'))
    prev_dsi = read_json(root / (PRIOR + '-dsi-finance-ledger.json'))
    session_confluence.validate_finances(root, read_json(root / (PRIOR + '.json')), prev, academy=prev_dsi)
    rows = ledger['transactions']
    prefix = prev['transactions']
    latest = rows[len(prefix):]
    require(ledger['schema_version'] == 12 and ledger['source'] == BEYOND_SOURCE
            and ledger['previous_ledger_ref'] == PRIOR + '-finance-ledger.json'
            and rows[:len(prefix)] == prefix and len({row['id'] for row in rows}) == len(rows),
            'Beyond the Veil: source, historical postings or transaction identity differs')
    require(len(latest) == len(POSTINGS) and {r['category']: r['cash_effect_cp'] for r in latest} == POSTINGS
            and all(r['amount_cp'] == abs(r['cash_effect_cp']) and r['source_ref'] == BEYOND_SOURCE
                    and r['date'] is None and r['account_id'] is None and r['advance'] is False
                    and (r['kind'], r['status'], r['direction']) ==
                    (('revenue', 'received', 'inflow') if r['cash_effect_cp'] > 0 else ('expense', 'paid', 'outflow'))
                    for r in latest), 'Beyond the Veil: posted cash movements differ')
    opening = 147662300
    closing = opening + sum(POSTINGS.values())
    scene = dict(zip(('date', 'time', 'location', 'session_status'), ENDPOINT), annual_day=74, season=None)
    require(ledger['bridge'] == dict(opening_cp=opening, post_festival_cp=155076300,
                                    closing_cp=closing, net_change_cp=closing-opening,
                                    prior_implemented_total_cp=prev['controlled_cash']['total_cp'],
                                    prior_bridge_verified=False)
            and ledger['as_of'] == scene
            and ledger['endpoint'] == dict(prev['endpoint'], as_of=scene, total_cp=closing, source_ref=BEYOND_SOURCE)
            and ledger['controlled_cash'] == dict(total_cp=closing, accounts=[],
                                                 allocation_status=state['money']['allocation_status'])
            and copper(state['money']['total_gp_sp'], 'latest domestic cash') == closing,
            'Beyond the Veil: domestic cash or older bridge differs')
    reserve, commitment, purse = 14550000, 2000000, 131000
    free = closing-reserve-commitment
    require(ledger['year859_domestic_allocations_cp'] == dict(protected_reserves=reserve,
            healing_springs_commitment=commitment, uncommitted_including_purse=free,
            personal_purse=purse, uncommitted_excluding_purse=free-purse)
            and ledger['year859_internal_transfers'] == [
                dict(id=f'year858-{winner}-champion-prize', amount_cp=10000, cash_effect_cp=0)
                for winner in ('dragon', 'adventurer')]
            and ledger['year859_foreign_account'] == dict(currency='AC', last_approved_amount=18600,
                                                        combined_with_domestic=False)
            and ledger['year859_business_reference_gp']['posted'] is False,
            'Beyond the Veil: domestic earmarks or excluded flows differ')
    fiscal = owner_data(root, 'entities/mechanics/grand-festival-of-dragons-year858.md', 'festival-accounts')
    require(sum(fiscal['revenue_cp'].values()) == POSTINGS['festival-revenue']
            and sum(fiscal['external_expenses_cp'].values()) == -POSTINGS['festival-external-expenses']
            and fiscal['net_cp'] == 7414000 and fiscal['internal_prize_transfers_cp'] == 20000,
            'Beyond the Veil: festival accounting differs')
    dsi = (read_json(root / 'state/dsi-finance-ledger.json') if academy is None else academy)
    require(dsi == dict(prev_dsi, previous_ledger_ref=PRIOR + '-dsi-finance-ledger.json',
                        year859_day74_report=dict(source_ref=BEYOND_SOURCE, academy_cp=5152250,
                                                  student_funds_cp=21063050, eligible_net_tithe_percent=25,
                                                  prior_bridge_verified=False))
            and copper(state['context']['academy']['latest_reported_cash_gp_sp'], 'academy cash') == 5152250
            and state['context']['academy']['included_in_party_total'] is False,
            'Beyond the Veil: independent academy and student accounts differ')
