"""Validate the supplied Year 857 endpoint and its governing registries."""
import json
import re

if __package__:
    from . import session_day145
    from .validate import CONFLUENCE_SOURCE, copper, read_json, require, unique_json
else:
    import session_day145
    from validate import CONFLUENCE_SOURCE, copper, read_json, require, unique_json

PRIOR = 'archive/checkpoints/year853-day145'
FORM_ORDER = ('F', 'E', 'D', 'C', 'B', 'A', 'S', 'S+')
AUXILIARY = {'black-runeblade': 150, 'white-runeblade': 150, 'sovereign-heart-ii': 250}
LATEST_POSTINGS = {
    'commercial-net': 1930000, 'trade-and-protection': 2700000, 'guild-gross': 2700000,
    'guild-commission': -270000, 'expedition-expenses': -130000, 'naval-operations': -1320000,
    'instructor-program': -150000, 'research-salaries': -73000, 'equipment-development': -3600000,
    'research-and-assimilation': -400000, 'material-collection': -80000,
}


def owner_data(root, owner, tag):
    match = re.search(r'```' + tag + r'\n(.*?)\n```', (root / owner).read_text(), re.S)
    require(match is not None, f'Confluence: {tag} registry missing')
    return json.loads(match[1], object_pairs_hook=unique_json)


def validate_checkpoint(root, state, historical=False):
    old = read_json(root / (PRIOR + '.json'))
    require(tuple(state[k] for k in ('date','time','location','status')) ==
            ('Year 857 Day 173','20:15','Ashvale Lodge, Theron’s Commercial Estate','PAUSED'),
            'Confluence: frozen endpoint differs')
    character = dict(old['theron'], hp=124, hp_max=124, mp=460, mp_max=460,
                     level=11, str=20, con=20, int=24, unspent_attributes=0)
    require(state['theron'] == character and state['world'] == old['world']
            and state['custody'] == old['custody'], 'Confluence: character or historical world differs')
    require(all(state['money'][k] == old['money'][k] for k in
                ('provisional_historic_gp_sp','office_petty_gp_sp')),
            'Confluence: separate cash exclusions changed')
    r = state['resources']
    unmasked = {'sovereign-dragonplate-ii':9,'frostguard-bracers':5,
                'sovereign-treads-ii':2,'sovereign-mantle-ii':2}
    require(r['equipped_defense_contributions'] == unmasked
            and (r['equipped_defense'],r['bracers_defense_bonus']) == (64,5)
            and (r['staff_mp'],r['staff_mp_max']) == (6000,6000)
            and r['aux_mana'] == {k:dict(current=v,max=v) for k,v in AUXILIARY.items()}
            and r['wagon_mp'] is None and r['wagon_mp_max'] == old['resources']['wagon_mp_max']
            and r['refitted_wagon_mana'] == old['resources']['refitted_wagon_mana'],
            'Confluence: distinct equipment reservoirs or DEF differ')
    require(character['mp_max']+r['staff_mp_max']+sum(AUXILIARY.values()) == 7010
            and r['chronos_eye_locked'] is True and r['dragon_slayer_locked'] is True,
            'Confluence: capacity or locked powers differ')
    evidence = state['provenance']
    require(evidence['adoption_source_ref'] == CONFLUENCE_SOURCE
            and evidence['historical_checkpoint_ref'] == PRIOR+'.json'
            and evidence['conditional_defense'] == 68
            and evidence['current_equipment'] ==
                dict(status='UNKNOWN', evidence_ref=None, night_sovereign_carried_not_equipped=None)
            and evidence['current_presence'] == dict(status='UNKNOWN',evidence_ref=None)
            and evidence['day173_readings'] == dict(hp=124,mp=460,nexus_mp=6000,source_ref=CONFLUENCE_SOURCE)
            and evidence['mp_bridge'] == dict(from_mp=420,to_mp=460,difference_mp=40,
                classification='NARRATED ENDPOINTS — INTERMEDIATE BRIDGE INCOMPLETE',recovery_events=[])
            and state['context']['companions_present'] == [],
            'Confluence: endpoint provenance or masked defense differs')
    if not historical:
        validate_mechanics(root)
        validate_world_registries(root)


def validate_mechanics(root):
    abilities = owner_data(root,'entities/mechanics/theron-abilities.md','passive-assimilation')
    require(abilities == dict(rates_mp_second=[1,6,18,36,54],mastery=5,personal_only=True,
                             uses_concentration=False,actual_elapsed_required=True,hp_recovery=False),
            'Confluence: passive recovery mechanics differ')
    staff = owner_data(root,'entities/items/sovereign-nexus.md','nexus-specification')
    require(staff['capacity_mp'] == 6000 and staff['direct_collection_mp_hour'] == 400
            and staff['ordinary_discount_percent'] == 40 and len(set(staff['modules'])) == len(staff['modules']) == 9
            and staff['active_actions_per_exchange'] == staff['separate_concentration_slots'] == 1
            and staff['circuits'] == dict(personal_to_staff_mp_min=600,staff_to_personal_mp_min=60,
                staff_to_personal_combat_mp_exchange=60,staff_to_aux_combined_mp_min=60,transfer_ratio=1),
            'Confluence: staff capacity, modules, finite action or transfer rules differ')
    permissions = staff['autonomous_spells_final_staff_mp']
    require(len(permissions) == 14 and permissions['Greater Healing'] == 21
            and permissions['Rune Barrier'] == 8
            and all(type(mp) is int and mp>0 for mp in permissions.values()),
            'Confluence: autonomous spell permissions differ')
    spells = owner_data(root,'entities/mechanics/theron-spells.md','advanced-spells')
    require(len(spells) == 17
            and all(spells[name]['staff_mp'] == cost for name,cost in permissions.items() if name in spells)
            and spells['Sovereign Glacial Dominion'] == dict(staff_mp=54,mastery=1,personal_mp=90)
            and spells["Blackscale's Final Intercession"] == dict(staff_mp=60,mastery=1,personal_mp=100),
            'Confluence: final tariffs or spell registry differ')
    path = 'entities/mechanics/way-of-the-dragon.md'
    forms = owner_data(root,path,'dragon-form-rules')
    require(set(forms) == set(FORM_ORDER) and all(
        forms[rank]['levels'] == [i*5+1,i*5+5] for i,rank in enumerate(FORM_ORDER)),
        'Confluence: Dragon Slayer stage rank bands differ')
    disciples = owner_data(root,path,'dragon-slayer-registry')
    require(len(disciples) == 14 and 'theron-ashvale' not in disciples
            and sum(x['rank']=='A' for x in disciples.values()) == 6
            and disciples['maeryn-sol']['donor'] is None
            and all(row['donor'] == 'vaeltharion' for k,row in disciples.items() if k!='maeryn-sol')
            and all(forms[row['rank']]['levels'][0] <= row['level'] <= forms[row['rank']]['levels'][1]
                    and row['individual_form_certification'] is None for row in disciples.values()),
            'Confluence: Donor lineage, ranks or unassessed form certification differs')
    idx = read_json(root/'index.json')['entries']
    require(set(disciples) <= {x['id'] for x in idx if x['type']=='characters'}
            and [x['id'] for x in idx if x['type']=='characters' and 'blackscale' in x['title'].lower()] ==
                ['theron-ashvale'], 'Confluence: unresolved roster reference or duplicate Blackscale')
    counts = owner_data(root,'entities/factions/dragon-slayer-academy.md','dsi-current-counts')
    require(counts == dict(enrollment=104,confirmed_guild=78,initiated_dsi=13,a_rank=6,individual_roster_complete=False),
            'Confluence: academy counts differ')


def validate_finances(root, state, ledger, academy=None):
    old_state = read_json(root/(PRIOR+'.json'))
    old_ledger = read_json(root/(PRIOR+'-finance-ledger.json'))
    old_dsi = read_json(root/(PRIOR+'-dsi-finance-ledger.json'))
    registries = read_json(root/(PRIOR+'-dsi-registries.json'))
    session_day145.validate_checkpoint(root,old_state)
    session_day145.validate_finances(root,old_state,old_ledger,academy=old_dsi,live_registries=registries)
    historical = old_ledger['transactions']
    rows = ledger['transactions']
    require(ledger['schema_version'] == 11 and ledger['source'] == CONFLUENCE_SOURCE
            and ledger['previous_ledger_ref'] == PRIOR+'-finance-ledger.json'
            and rows[:len(historical)] == historical,
            'Confluence: financial source or historical postings changed')
    ids = [row['id'] for row in rows]
    require(len(set(ids)) == len(ids),'Confluence: duplicate transaction')
    recent = rows[len(historical):]
    require({row['category']:row['cash_effect_cp'] for row in recent} == LATEST_POSTINGS
            and len(recent)==len(LATEST_POSTINGS)
            and all(row['amount_cp'] == abs(row['cash_effect_cp']) and row['source_ref'] == CONFLUENCE_SOURCE
                    and row['account_id'] is None and row['date'] is None and row['advance'] is False
                    and row['reported_days'] == [126,173]
                    and (row['direction'],row['kind'],row['status']) ==
                       (('inflow','revenue','received') if row['cash_effect_cp']>0 else ('outflow','expense','paid'))
                    for row in recent),
            'Confluence: latest window differs from reported postings')
    closing = 190257300 + sum(LATEST_POSTINGS.values())
    require(ledger['bridge'] == dict(opening_cp=190257300,closing_cp=closing,net_gain_cp=1307000,
                                    prior_implemented_total_cp=28892800,prior_bridge_verified=False)
            and ledger['controlled_cash'] == dict(total_cp=closing,accounts=[],
                                                   allocation_status=state['money']['allocation_status'])
            and copper(state['money']['total_gp_sp'],'Confluence reported cash') == closing == 191564300,
            'Confluence: reported cash or unsupported historical bridge differs')
    reserves = ledger['earmarked_reserves_cp']
    require(reserves == dict(three_month_operations=8527500,cargo_procurement=1950000,emergency=600000)
            and ledger['unreserved_reported_cp'] == closing-sum(reserves.values()) == 180486800,
            'Confluence: internal earmarks differ')
    scene = dict(old_ledger['as_of'],date=state['date'],time=state['time'],location=state['location'],
                 annual_day=173,session_status='PAUSED')
    require(ledger['as_of'] == scene and ledger['endpoint'] ==
            dict(old_ledger['endpoint'],as_of=scene,total_cp=closing,source_ref=CONFLUENCE_SOURCE,
                 classification='REPORTED PLAYED ENDPOINT'),'Confluence: financial endpoint differs')
    dsi = read_json(root/'state/dsi-finance-ledger.json') if academy is None else academy
    require(set(dsi) == set(old_dsi)|{'year857_day173_report'}
            and all(dsi[k] == old_dsi[k] for k in old_dsi if k!='previous_ledger_ref')
            and dsi['previous_ledger_ref'] == PRIOR+'-dsi-finance-ledger.json',
            'Confluence: academy historical ledger changed')
    report = dsi['year857_day173_report']
    require((report['academy_cp'],report['aggregate_student_savings_cp'],report['eligible_net_tithe_percent'],
             report['enrollment'],report['confirmed_guild'],report['prior_bridge_verified']) ==
            (3589250,10304050,25,104,78,False) and report['source_ref'] == CONFLUENCE_SOURCE
            and copper(state['context']['academy']['latest_reported_cash_gp_sp'],'Confluence academy cash') == 3589250
            and state['context']['academy']['included_in_party_total'] is False,
            'Confluence: independent academy funds or reported scope differs')


def validate_world_registries(root):
    vault = owner_data(root,'entities/items/sovereign-dragon-vault.md','dragon-vault-balance')
    initial, initial_used = vault['initial_receipts'], vault['initial_consumption']
    intact = initial['intact'] - initial_used['intact']
    fragments = initial['fragments'] - initial_used['fragments']
    exceptional = vault['initial_remaining_s_plus']
    for period in vault['periods']:
        intact += period['intact'] - period['used_intact']
        fragments += period['fragments'] - period['used_fragments']
        exceptional += period['received_s_plus'] - period['used_s_plus']
        require(0 <= exceptional <= intact and fragments >= 0, 'Confluence: stock overdrawn')
    require(vault['closing'] == dict(intact=intact,fragments=fragments,s_plus=exceptional)
            == dict(intact=701,fragments=1673,s_plus=39)
            and vault['future_offers_included'] is False and vault['later_withdrawal_donor_allocation'] is None,
            'Confluence: material ledger differs')
    fleet = owner_data(root,'entities/mechanics/sovereign-commercial-and-naval-register.md','commercial-naval-register')
    ships = fleet['warships'] + fleet['merchant_and_expedition_ships']
    idx = {row['id'] for row in read_json(root/'index.json')['entries'] if row['type']=='characters'}
    require(len(fleet['warships']) == 6 and len(fleet['merchant_and_expedition_ships']) == 3
            and len({row['name'] for row in ships}) == 9
            and {row['captain_id'] for row in ships} <= idx and fleet['fishing_boats'] == 6
            and sum(row['crew'] for row in fleet['warships']) + fleet['headquarters_positions'] == 374
            and sum(fleet['properties_acres'].values()) == 460
            and sum(fleet['monthly_budget_gp'].values()) == 28425,'Confluence: fleet, land, or budget differs')
    ae = fleet['contracts']['AE-001']
    require(ae['net_gp'] == ae['export_gp'] + ae['import_sales_gp'] - ae['procurement_gp'] - ae['handling_gp']
            == 1500 and ae['delivered'] is ae['paid'] is True, 'Confluence: Aereth agreement differs')
    ventures = owner_data(root,'entities/factions/sovereign-fellowship.md','fellowship-ventures')
    require(len(ventures) == len({x['manager_id'] for x in ventures}) == 7
            and {x['manager_id'] for x in ventures} <= idx and sum(x['latest_net_gp'] for x in ventures) == 990,
            'Confluence: separate fellowship ventures differ')
    waymarks = owner_data(root,'entities/quests/recognition-of-the-confluence.md','waymark-register')
    require(waymarks['authenticated'] is True and waymarks['access_authorized'] is False
            and [x['number'] for x in waymarks['waymarks']] == list(range(1,8))
            and waymarks['recognition_requirements'] ==
                ['independent witness','recognized custodian','voluntary passage'],
            'Confluence: waymarks or access differ')
