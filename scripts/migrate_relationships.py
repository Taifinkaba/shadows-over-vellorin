"""Reproduce the initial evidence migration. Default is a read-only drift check."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import yaml

if __package__:
    from .relationships import ATTRIBUTES, DOMAINS, ROMANTIC
    from .validate_relationships import DIMENSIONS, GROUP_ATTRIBUTES, STORE
else:
    from relationships import ATTRIBUTES, DOMAINS, ROMANTIC
    from validate_relationships import DIMENSIONS, GROUP_ATTRIBUTES, STORE

ROAD = "changes/chronicles/year861-days079-102-wandering-bard.md"
CLOSE = "changes/chronicles/year862-day61-hidden-treasures.md"
GRAPH = "archive/legacy-modules/people/08-vii-npc-relationship-information-graph.md"
COMPANY = "entities/factions/crossroads-company.md"
ANIMALS = {"barrow", "shade", "ember", "alpha"}
LEVEL_FOUR = {"theron-ashvale", "garrun-flintbeard", "vaeltharion", "tomas", "caelrix"}
PLAYER = {"theron-ashvale", "duskiel"}
FAMILY = {"father", "mother", "sister", "brother", "younger_brother", "older_brother", "uncle", "guardian",
          "ward", "grandmother", "grandson", "children", "nephew", "niece"}
PROFILES = {
    "elira-dawnpetal": (["patient", "shy", "protective"], ["medicinal plants"],
                        ["Study medicinal plants across the continent."], "Former rural shelter assistant."),
    "garrun-flintbeard": (["dependable", "blunt", "patient"], ["smithing"],
                          ["Reopen his late father's forge."], "Previously left a reckless adventuring party."),
    "fenn-quickwhistle": (["inventive", "excitable", "occasionally nervous"], ["mechanical instruments"],
                          ["Become a dungeon surveyor."], "Former locksmith and joint inventor."),
    "veyla-thornroot": (["straightforward", "humorous", "protective"], [], ["Support her parents' farm."], None),
    "iselle-moonbrook": (["reserved", "scholarly"], ["hydromancy"], [], None),
}
MEMBERS = ["garrun-flintbeard", "veyla-thornroot", "fenn-quickwhistle", "iselle-moonbrook", "elira-dawnpetal", "duskiel"]


def baseline(ident, participants):
    return {
        "schema_version": 1, "relationship_id": ident, "participants": participants,
        "relationship_categories": [], "formal_statuses": [], "established_at": None,
        "directions": [], "agreements": [], "boundaries": [], "gifts": [], "promises": [],
        "favors": [], "event_refs": [], "source_refs": [], "verification_status": "source-supported",
    }


def direction(source, target):
    return {
        "source_id": source, "target_ref": target, "perception_id": f"perception-{source}--{target}",
        "player_controlled": source in PLAYER, "attributes": dict.fromkeys(sorted(ATTRIBUTES)),
        "non_applicable_attributes": sorted(ROMANTIC) if {source, target} & ANIMALS else [],
        "qualitative_evidence": [], "first_impression": None, "compatibility": dict.fromkeys(sorted(DOMAINS)),
        "satisfaction": {}, "dynamics": [], "sentiments": [], "companionship": {},
        "known_boundary_refs": [], "last_interaction_at": None, "last_assessment_at": None,
        "visibility": "player_known",
    }


def migrate(root):
    entries = {row["id"]: row for row in json.loads((root / "index.json").read_text())["entries"]}
    audit, profiles, records, events = {}, {}, {}, []
    relation_ids = defaultdict(set)
    candidates = {"characters", "creatures", "factions"}
    post_migration_tags = {"year862-day117", "vlcs-population-handoff", "session-vi"}
    for ident, entry in entries.items():
        if entry["type"] not in candidates or post_migration_tags.intersection(entry.get("tags", [])):
            continue
        path = root / entry["path"]
        # Read each candidate. Restricted owners are accounted for without exporting their contents.
        raw = path.read_text()
        match = re.search(r"## Character sheet\s*```yaml\n(.*?)\n```", raw, re.S)
        sheet = yaml.safe_load(match[1])["character_sheet"] if match and entry["visibility"] != "gm-secret" else {}
        restricted = entry["visibility"] == "gm-secret"
        audit[ident] = {
            "entity_id": ident, "type": entry["type"], "inspected": True,
            "source_refs": [] if restricted else [entry["path"]],
            "relationship_evidence": "restricted" if restricted else "reference pending review",
            "social_profile_evidence": "restricted" if restricted else "no qualified profile extracted",
            "relationship_records": [], "unsupported_fields": ["current assessment"],
            "conflicts": [], "verification_status": "restricted" if restricted else "unassessed",
            "tracking_level": 4 if ident in LEVEL_FOUR else 3 if ident in MEMBERS or ident in ANIMALS else 1,
        }
        if not restricted:
            for role, targets in (sheet.get("relationships") or {}).items() if isinstance(sheet.get("relationships"), dict) else ():
                if role not in FAMILY | {"bonded_wolf"}:
                    continue
                for target in targets if isinstance(targets, list) else [targets]:
                    if not isinstance(target, str) or target not in entries or entries[target]["visibility"] == "gm-secret":
                        continue
                    category = "family" if role in FAMILY else "companionship"
                    add_relation(records, relation_ids, ident, target, category, role.replace("_", "-"),
                                 f"Character record identifies the counterpart as {role.replace('_', ' ')}.", [entry["path"]])

    def relation(a, b, category, status, note, *refs):
        return add_relation(records, relation_ids, a, b, category, status, note, list(refs))

    for other in ("garrick-vale", "nyx-thorne", "lyra-moonvale"):
        relation("theron-ashvale", other, "adventuring", "expedition-ally",
                 "Established independent main expedition companion.", GRAPH, entries[other]["path"])
    relation("theron-ashvale", "tomas", "professional", "estate-steward",
             "Tomas has independent authority for ordinary estate operations within sourced limits.", entries["tomas"]["path"], CLOSE)
    relation("theron-ashvale", "vaeltharion", "social", "friend",
             "Established friendship and Eighth Witness partnership. Participation remains voluntary.", GRAPH, entries["vaeltharion"]["path"])
    relation("theron-ashvale", "vaeltharion", "magical", "independent-dsi-cofounder",
             "Historical DSI cofounding is governed by the academy and dragon records.", entries["vaeltharion"]["path"])
    relation("theron-ashvale", "caelrix", "magical", "bonded-spirit",
             "Established Nexus spirit partnership, with independent decision and action limits.", entries["caelrix"]["path"])
    relation("theron-ashvale", "aeloryn", "magical", None,
             "First Hour interaction with the independent guardian. No allegiance inferred.", entries["aeloryn"]["path"])
    relation("theron-ashvale", "aevythera", "magical", "dragon-mentor",
             "Chronos Eye mentorship. Distinct from Aeloryn.", entries["aeloryn"]["path"], entries["aevythera"]["path"])
    for dragon in ("aurelith", "tharosyn"):
        if dragon in entries:
            relation("vaeltharion", dragon, "social", None, "Voluntary reunion and shared gathering.",
                     entries["vaeltharion"]["path"])
    for person in ("theron-ashvale", "garrick-vale", "nyx-thorne", "lyra-moonvale"):
        relation(person, "alpha", "companionship", "independent-companion",
                 "Alpha historically accompanied the expedition and remains independent.", GRAPH, entries["alpha"]["path"])
    relation("duskiel", "barrow", "companionship", "animal-companion",
             "Personal traveling horse and equipment carrier. Follow Barrow's carrying and welfare limits.", entries["barrow"]["path"])
    for member in MEMBERS[1:]:
        relation("garrun-flintbeard", member, "adventuring", "party-captain",
                 "Garrun independently leads the company's ordinary field and business decisions.", COMPANY)
    fenn = relation("duskiel", "fenn-quickwhistle", "professional", "joint-inventor",
                    "Joint invention history and existing ownership terms are controlled by the individual business and item owners.",
                    entries["fenn-quickwhistle"]["path"], ROAD)
    elira = relation("duskiel", "elira-dawnpetal", "romance", "romantic-companions",
                     "Sourced romantic companionship. Elira retains independent judgment.", entries["elira-dawnpetal"]["path"], ROAD)
    relation("duskiel", "mireya-willowmist", "social", "casual-companion",
             "Historical adult casual companionship. No exclusivity or current contact inferred.", entries["mireya-willowmist"]["path"])
    relation("duskiel", "dagna-hearthbell", "romance", "casual-romantic-acquaintance",
             "Recorded casual romantic acquaintance.", entries["dagna-hearthbell"]["path"])
    relation("duskiel", "kaela", "romance", None,
             "Romantic connection reported during the Year 861 festival. Status and current terms unassessed.", CLOSE)
    for merchant, term in (("velithra-nox", "arcane research trade"), ("mavena-voss", "salvage intelligence"),
                           ("berrik-stonehand", "inspection and restoration")):
        relation("duskiel", merchant, "professional", None, f"Documented {term}.", entries[merchant]["path"], CLOSE)

    def historical(record, ident, event_type, year, day, description, refs, **extra):
        events.append({
            "schema_version": 1, "event_id": ident, "relationship_id": record["relationship_id"],
            "direction_ref": None, "event_type": event_type, "classification": "historical",
            "occurred_at": {"year": year, "day": day, "time": None} if year else None,
            "location_ref": None, "initiator_ref": None, "description": description,
            "resolution": {"method": "historical-evidence", "outcome": "recorded", "roll_ref": None},
            "visibility": "player_known", "discovery_refs": [], "source_refs": refs,
            "supersedes_event_id": None, **extra,
        })

    agreement = {
        "id": "elira-duskiel-day89-discussion", "participants": elira["participants"], "domain": "romantic-exclusivity",
        "terms": "Duskiel discussed nonexclusive intentions. Elira requested honesty. Mutual terms and exact wording remain unverified.",
        "status": "intentions-discussed", "accepted_by": [], "established_at": {"year": 861, "day": 89, "time": None},
        "scope": "Day 89 discussion", "conditions": [], "amendments": [], "termination_conditions": [],
        "source_refs": [ROAD], "visibility": "player_known",
    }
    historical(elira, "history-elira-duskiel-861-089", "boundary-discussion", 861, 89,
               "Nonexclusive intentions discussed. Elira requests honesty.", [ROAD],
               detail_changes=[{"collection": "agreements", "before_status": None, "value": agreement}])
    historical(elira, "history-elira-duskiel-862-053", "shared-activity", 862, 53,
               "The outing and dinner strengthened affection, familiarity and trust qualitatively. A picnic was suggested.", [CLOSE])
    historical(fenn, "history-fenn-duskiel-workshop", "professional-cooperation", None, None,
               "Fenn may use the workshop when Duskiel is home. Exact date within Days 40–42 remains unverified.", [CLOSE])
    company_rel = records["rel-duskiel--garrun-flintbeard"]
    historical(company_rel, "history-crossroads-toll-station", "shared-combat", None, None,
               "Crossroads worked under Garrun during the Day 58–61 toll-station contract. Closing readiness recovered.", [CLOSE])
    for ident, traits in PROFILES.items():
        personality, interests, ambitions, context = traits
        profiles[ident] = {
            "schema_version": 1, "character_id": ident, "tracking_level": audit[ident]["tracking_level"],
            "personality_traits": personality, "core_values": [], "interests": interests, "hobbies": [],
            "likes": [], "dislikes": [], "fears": [], "ambitions": ambitions, "dealbreakers": [],
            "conversation_preferences": [], "lifestyle_preferences": [], "social_needs": [],
            "communication_style": None, "conflict_style": None, "emotional_expression": None, "humor_style": None,
            "personality_dimensions": dict.fromkeys(sorted(DIMENSIONS)), "gift_preferences": {"favorites": [], "liked": [], "disliked": []},
            "romantic_eligibility": "unassessed", "eligibility_source_refs": [],
            "romantic_preferences": {"orientation": None, "preferred_traits": [], "appearance_preferences": [],
                                     "courtship_preferences": [], "exclusivity_preference": None},
            "compatibility_preferences": {}, "compatibility_traits": {},
            "context": context, "verification_status": "established-qualitative",
            "visibility": "player_known", "source_refs": [entries[ident]["path"]],
        }
    for ident, row in audit.items():
        ids = sorted(relation_ids[ident])
        if ids:
            row["relationship_evidence"] = "sourced pointers and/or played evidence"
            row["relationship_records"] = ids
            row["verification_status"] = "partially-migrated"
            row["tracking_level"] = max(2, row["tracking_level"])
        if ident in profiles:
            row["social_profile_evidence"] = "sourced qualitative profile"
    for ident, note in {
        "elira-dawnpetal": "Day 89 exact agreement terms require the original discussion. Distinct from Dawnfield.",
        "elira-dawnfield": "Do not combine Dawnfield and Dawnpetal records.",
        "shade": "Older 5/5 magical bond readings are historical. Latest owner reports 3/5.",
        "ember": "Keep Ember and Frostmoon distinct pending original identity evidence.",
    }.items():
        audit[ident]["conflicts"].append(note)
    group = {
        "schema_version": 1, "group_id": "crossroads-company", "membership_source_ref": COMPANY,
        "assessed_members": MEMBERS, "attributes": dict.fromkeys(sorted(GROUP_ATTRIBUTES)),
        "strengths": ["Observed coordinated field roles under Garrun."],
        "weaknesses": [], "unresolved_conflicts": [], "field_trial_refs": [CLOSE],
        "last_assessed_at": None, "source_refs": [COMPANY, CLOSE], "visibility": "player_known",
    }
    files = {f"records/{ident}.json": r for ident, r in sorted(records.items())}
    files.update({"profiles.json": list(profiles.values()), "events/historical.json": events,
                  "groups/crossroads-company.json": group, "migration/inventory.json": list(audit.values())})
    registry = {
        "schema_version": 1, "public_identity_refs": {"duskiel": "Duskiel"},
        "player_controlled_refs": sorted(PLAYER), "animal_refs": sorted(ANIMALS),
        "profiles": [f"{STORE}/profiles.json"], "records": [f"{STORE}/{name}" for name in files if name.startswith("records/")],
        "events": [f"{STORE}/events/historical.json"], "groups": [f"{STORE}/groups/crossroads-company.json"],
    }
    return dict(files, **{"registry.json": registry})


def add_relation(records, relation_ids, a, b, category, status, note, refs):
    pair = sorted([a, b])
    ident = "rel-" + "--".join(pair)
    record = records.setdefault(ident, baseline(ident, pair))
    if category not in record["relationship_categories"]:
        record["relationship_categories"].append(category)
    record["source_refs"] = list(dict.fromkeys(record["source_refs"] + refs))
    if status:
        status_id = f"{ident}-{a}-{status}"
        if status_id not in {row["id"] for row in record["formal_statuses"]}:
            record["formal_statuses"].append({
                "id": status_id, "participants": pair, "type": status, "source_id": a,
                "status": "recorded", "terms": note, "established_at": None, "ended_at": None,
                "source_refs": refs, "visibility": "player_known",
            })
    if not record["directions"]:
        record["directions"] = [direction(a, b), direction(b, a)]
    # Established shared facts belong to the relationship. A reverse emotional assessment is never inferred.
    source_direction = next(d for d in record["directions"] if d["source_id"] == a)
    if note not in {q["description"] for q in source_direction["qualitative_evidence"]}:
        source_direction["qualitative_evidence"].append({"description": note, "source_refs": refs, "visibility": "player_known"})
    relation_ids[a].add(ident)
    relation_ids[b].add(ident)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--write-initial", action="store_true", help="create missing migration files only")
    args = parser.parse_args()
    mismatches = []
    for ref, value in migrate(args.root).items():
        path = args.root / STORE / ref
        if ref == "registry.json" and (args.root / STORE / "migration/day61-registry.json").is_file():
            path = args.root / STORE / "migration/day61-registry.json"
        expected = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
        if args.write_initial and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected)
        if not path.is_file() or path.read_text() != expected:
            mismatches.append(ref)
    if mismatches:
        parser.exit(1, "Migration differs: " + ", ".join(mismatches) + "\n")
    print("Initial relationship migration reproduced.")


if __name__ == "__main__":
    main()
