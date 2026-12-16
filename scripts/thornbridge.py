"""Session 3 snapshot checks. Preserve the Day 117 adoption as the opening."""
if __package__:
    from . import session_mind_behind_mask as mask
    from .validate import THORN_SOURCE, read_json, require
else:
    import session_mind_behind_mask as mask
    from validate import THORN_SOURCE, read_json, require

OPEN = "archive/checkpoints/year862-day117"
PLACE = "Roadhouse Mk II, Stonebridge Stables, Thornbridge"


def validate_checkpoint(root, state):
    validate_supplement(read_json(root / "state/session3.json"))
    prior = read_json(root / (OPEN + ".json"))
    mask.validate_checkpoint(root, prior)
    p = state["provenance"]
    require((state["date"], state["time"], state["location"], state["status"]) ==
            ("Year 862 Day 241", "22:30", PLACE, "ENDED") and p["session"] == 3 and p["chapter"] == "IV"
            and p["historical_checkpoint_ref"] == OPEN + ".json" and p["adoption_source_ref"] == THORN_SOURCE,
            "Session 3 endpoint differs")
    require(all(state[k] == prior[k] for k in ("world", "money", "theron", "custody"))
            and state["resources"] == dict(prior["resources"], equipped_defense=90,
                                           equipped_defense_contributions={"reported-kit-total-bonus": 18})
            and p["conditional_defense"] == {"internal_mana_armor_ii": 108}, "unsupported progression")
    require(p["wandering_bard"] == dict(prior["provenance"]["wandering_bard"], active_persona="Duskiel",
            active_contract="Beneath Thornbridge", legion_total=2595, earned_purse_cp=155743,
            next_meeting="Day 242 evening, Liora Fernwhisper at The Thorned Stag", next_chapter=None),
            "Session 3 ownership or company mismatch")


def validate_finances(root, state, ledger):
    ref = OPEN + "-finance-ledger.json"
    prior = read_json(root / ref)
    mask.validate_finances(root, read_json(root / (OPEN + ".json")), prior)
    stamp = dict(date=state["date"], time=state["time"], location=PLACE, annual_day=241,
                 season=None, session_status="ENDED")
    accounts = prior["wandering_accounts"]
    purse = accounts["earned-personal-purse"]
    opening = purse["balance_cp"]
    reported = state["provenance"]["wandering_bard"]["earned_purse_cp"]
    purse.update(balance_cp=reported, day241_reconciliation=dict(opening_cp=opening, reported_cp=reported,
                 net_change_cp=reported-opening, postings=[], **reconcile_purse(
                     read_json(root / "state/session3-purse.json"), opening, reported)))
    r = ledger["session3_reports_cp"]
    require(r["crossroads_receipts"] == dict(seven_bandits=5600, kaelen=4000, liora=4000, aldren=4500)
            and sum(r["crossroads_receipts"].values()) == r["crossroads_total"] == 18100
            and r["distribution"] is None and r["unearned"] == 42000, "company settlement not earned")
    require(r["appraisals"] == dict(ornaments=98000, casket=115000, signet=80000, chalice=54000)
            and r["golden_crown_currency"] == 2275500 and r["included_disposition"] == 371500
            and sum(r["appraisals"].values()) + r["golden_crown_currency"] == r["gross_assets"] == 2622500
            and r["animal_allocation"] == 500 and r["allocation_parent"] == "earned-personal-purse"
            and r["golden_crown_opening"] == 1904000 and r["disposition_gross"] == 386000
            and r["disposition_expenses"] == 14500
            and r["disposition_gross"] - r["disposition_expenses"] == r["included_disposition"]
            and r["golden_crown_opening"] + r["included_disposition"] == r["golden_crown_currency"], "cash or valuation mismatch")
    prior.update(schema_version=18, source=THORN_SOURCE, previous_ledger_ref=ref, as_of=stamp,
                 session3_reports_cp=r)
    prior["endpoint"].update(as_of=stamp, source_ref=THORN_SOURCE)
    require(ledger == prior and reported == 155743, "unsupported Session 3 posting")


def validate_supplement(data):
    """Reject duplicated effects or unsupported changes to the reported baseline."""
    require(data["source"] == THORN_SOURCE and data["elapsed_minutes"] == 124*1440 + 90,
            "single external clock required")
    events = data["events"]
    require([row["id"] for row in events] == [f"s3-{i}" for i in range(1, 29)]
            and len({row["topic"] for row in events}) == 28
            and all(row["effects"] == [] and row["precision"] == "within-session" for row in events),
            "duplicate or replayed source scene")
    legion = data["legion"]
    require(legion["total"] == 2595 and legion["protected"] == 2573 and legion["experimental"] == 22
            and legion["manifest_limit"] is None and legion["personal_assessment_pending"] == 7
            and legion["automatic_remote_extraction"] is False, "Legion counts or extraction authority")
    research = data["research"]
    mental = research["mental"]
    require(mental == dict(certified=24, experimental=48, minutes=10, subjective_minutes=240,
                           cost_mp=90, regen_max_per_second=54, physical_acceleration=False)
            and not research["new_rewards"] and research["harvest_remaining"] is None,
            "unsupported certification or reward")
    build = data["construction"]
    instrument, links = build["encore"], build["links"]
    require((instrument["demonstrated_mp"], instrument["target_mp"], instrument["expansion"],
             instrument["release"], instrument["recharge"]) == (75000, 100000, "failed", "pending", "experimental")
            and (links["controlled_km"], links["target_km"], links["mp_per_collar"]) == (5, 15, 300)
            and links["barrier"] == "bench validated"
            and links["experimental"] == ["automatic healing", "sensory sharing"], "construction status")
    fleet = data["transport"]
    road = fleet["Duskiel"]
    require((road["horses"], road["received_heavy_draft"], road["woodland"]) == (13, 6, 6)
            and fleet["Venom"] == dict(horses=28, vehicle_count=20)
            and road["vehicles"] == dict.fromkeys(["Roadhouse Mk II", "Animal transport carriage",
                "Covered freight wagon", "Utility cart"], "good working condition"), "fleet custody or condition")
    require(data["salvage"] == dict(section=17, owner="Duskiel", blue_crystals=14, parasite_fragments=9,
            damaged_mining_tools=8, iron_lb=36, copper_lb=22, damaged_armor_sets=2, broken_weapons=3,
            document_sheets=4, crystal_identity=None, response="waterborne mana"), "salvage custody or count")
    animals = data["companions"]
    require(animals["owner"] == "Duskiel" and animals["closing_supplies"] is None
            and animals["cure_confirmed"] is False and animals["reinforced_hemp_purchase_ft"] == 100
            and animals["supplies_before_use"] == dict(hay_lb=1107, grain_lb=376, meat_lb=438,
                salt_blocks=4, rope_ft=160, coils=2), "unsupported animal recovery or supply count")
    rel = data["relationships"]
    require(rel["liora"]["romance"] is None and rel["liora"]["dinner"] == "accepted"
            and rel["liora"]["persona"] == "Duskiel" and rel["liora"]["discovery_grants"] == []
            and rel["vespara_face_seen"] is False, "relationship or discovery boundary")
    require(data["company"]["captain"] == "garrun-flintbeard" and data["company"]["duskiel_commands"] is False
            and data["contract"]["paid"] is False and len(data["contract"]["open"]) == 6
            and data["appointment"] == dict(section=20, year=862, day=242, when="evening",
                guest="Liora Fernwhisper", venue="The Thorned Stag", reserved=True, advance_due_cp=0),
            "company authority, unpaid work or reservation")

    timeline = data["transcript"]["timeline"]
    require(timeline[0][:2] == [117, 84] and timeline[-1][:2] == [241, 83253]
            and [t[0] for t in timeline] == sorted(t[0] for t in timeline)
            and len({t[1] for t in timeline}) == len(timeline), "chronology drift")
    require(instrument["milestones"] == [[76514, 50000], [79242, 75000], [80977, 75000]]
            and research["evening_trials"]["reservoir"] == 1, "failed expansion cannot erase prior trial")
    require([c["cycles"] for c in research["cycles"]] == [4, 6, 12]
            and all((c["minutes"], c["subjective_hours"], c["mp"]) ==
                    (10*c["cycles"], 4*c["cycles"], 90*c["cycles"]) for c in research["cycles"]),
            "concurrent research accounting")
    roster = legion["registry"]
    require(set(roster) == {f"SS{i:03}" for i in range(88, 143)}
            and len(set(roster.values())) == 55 and all(roster.values())
            and legion["history"][-2:] == [[75343, 1894], [76418, 2595]]
            and sum(legion["final_batch"]["extracted"]) == 701, "recruitment history")
    require(animals["after_evening_feed"] == dict(line=80870, day=240, hay_lb=1016, grain_lb=357,
            meat_lb=419, gift_venison_lb=3, reinforced_ft=100, ordinary_ft=60)
            and animals["later_reward"]["meat_lb"] == 1 and animals["observations"]["Ragnar"] == [79,94,10],
            "dated feed or companion evidence")
    require(data["contract"]["maximum_cp"] == 42000 + data["contract"]["rescue_received_cp"]
            + data["contract"]["prevention_bonus_cp"] == 56000
            and sum(data["atlas"]["books_cp"].values()) == 16000, "conditional rewards or unbought books")


def reconcile_purse(data, opening, reported):
    """Compare consecutive reported snapshots without posting differences."""
    prior_line = explained = residual = 0
    balance = opening
    seen = set()
    for period in data["periods"]:
        total = 0
        for row in period["evidence"]:
            key = (row["line"], row["label"])
            require(key not in seen and prior_line < row["line"] <= period["through_line"]
                    and type(row["cp"]) is int, "duplicate or misplaced transaction evidence")
            seen.add(key)
            total += row["cp"]
        require(prior_line < period["balance_line"] <= period["through_line"]
                and period["reported_cp"] == balance + total + period["residual_cp"],
                "purse interval arithmetic")
        balance, prior_line = period["reported_cp"], period["through_line"]
        explained += total
        residual += period["residual_cp"]
    require(len(data["periods"]) == 53 and balance == reported and prior_line == 83283
            and residual == 19342 and explained == -29246, "purse history drift")
    return dict(unexplained_cp=residual, identified_change_cp=explained, evidence_ref="state/session3-purse.json")
