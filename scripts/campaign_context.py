"""Retrieve compact capability and scene context from existing campaign owners."""
import argparse
import json
from pathlib import Path
import re

if __package__:
    from .campaign_calendar import checkpoint_view
    from .equipment import equipment_context
    from .relationship_context import build_relationship_context
    from .validate import read_json, repository_file, require
else:
    from campaign_calendar import checkpoint_view
    from equipment import equipment_context
    from relationship_context import build_relationship_context
    from validate import read_json, repository_file, require

ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES = "state/theron-capabilities.json"


def read_capabilities(root):
    data = read_json(root / CAPABILITIES)
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    require(data["schema_version"] == 1, "unsupported capability schema")
    seen = set()
    for entry in data["entries"]:
        require(set(entry) == {"id", "topics", "certification", "summary", "owner_ids"}, "invalid capability fields")
        require(entry["id"] not in seen, "duplicate capability ID")
        seen.add(entry["id"])
        require(entry["topics"] and entry["owner_ids"] and entry["summary"], "capability requires context and evidence")
        require(entry["certification"] in {"certified", "mixed", "theory", "historical", "reference"},
                "unsupported capability classification")
        for owner in entry["owner_ids"]:
            require(owner in index and index[owner]["visibility"] != "gm-secret", "capability owner is missing or restricted")
            repository_file(root, index[owner]["path"], "capability owner")
    return data, index


def permits_ability(policy, action):
    """Check Venom's persona boundary; unknown actions require GM review."""
    if action in policy["restricted"]:
        return False
    if action in policy["approved"]:
        return True
    return None


def build_context(root, actor, topics=(), entity_ids=(), participants=(), *,
                  combat_encounter=None, combat_observation=None, observer=None,
                  economy_accounts=(), market=None, inventory_panels=(), equipment_view=None, magic_query=None, spell_query=None, progression_subject=None, education_query=None, engineering_query=None,
                  advanced_query=None, ecology_query=None, mythology_query=None, religion_query=None, faction_query=None, underworld_query=None, guild_query=None, quest_query=None, travel_query=None, weather_region=None, weather_state=None, wardrobe_query=None, culinary_query=None):
    if "culinary" in topics:
        if __package__:
            from .culinary_system import culinary_context
        else:
            from culinary_system import culinary_context
        return {"culinary": culinary_context(root, actor, **(culinary_query or {}))}
    checkpoint = read_json(root / "state/checkpoint.json")
    scene = {key: checkpoint[key] for key in ("date", "time", "location", "status")}
    persona = "theron" if actor == "theron-ashvale" else actor
    if "clothing" in topics or "exposure" in topics:
        if __package__:
            from .clothing import wardrobe_context
        else:
            from clothing import wardrobe_context
        return {"scene": scene, "clothing": wardrobe_context(root, actor, **(wardrobe_query or {}))}
    if "weather" in topics:
        if __package__:
            from .weather import checkpoint_weather
        else:
            from weather import checkpoint_weather
        calendar = checkpoint_view(checkpoint)
        return {"scene": scene, "calendar": calendar,
                "weather": checkpoint_weather(root, checkpoint, calendar, actor,
                                               region=weather_region, state=weather_state)}
    if "calendar" in topics:
        return {"scene": scene, "calendar": checkpoint_view(checkpoint)}
    if "travel" in topics:
        if __package__:
            from .travel_context import context
        else:
            from travel_context import context
        return {"travel": context(root, actor, **(travel_query or {}))}
    if "quests" in topics:
        if __package__:
            from .quest_context import context
        else:
            from quest_context import context
        return {"quests": context(root, actor, **(quest_query or {}))}
    if "guilds" in topics:
        if __package__:
            from .guild_context import context
        else:
            from guild_context import context
        return {"guilds": context(root, actor, **(guild_query or {}))}
    if "underworld" in topics:
        if __package__:
            from .underworld import context
        else:
            from underworld import context
        return {"underworld": context(root, actor, **(underworld_query or {}))}
    if "combat-scene" in topics:
        if __package__:
            from .combat_context import public_combat_view
        else:
            from combat_context import public_combat_view
        view = public_combat_view(combat_encounter, combat_observation, observer=observer, persona=actor)
        if observer == "gm" or (observer == "player" and (view["active_encounter"] or {}).get("player")):
            view["equipment"] = equipment_context(root, persona, observer=observer, expanded=True,
                                                  checkpoint=checkpoint)
        return {"scene": scene, "actor": actor, **view}
    if "factions" in topics:
        if __package__:
            from .factions import faction_context
        else:
            from factions import faction_context
        return {"scene": scene, **faction_context(root, actor, **(faction_query or {}))}
    if "religion" in topics:
        if __package__:
            from .religion import religion_context
        else:
            from religion import religion_context
        return {"scene": scene, **religion_context(root, actor, **(religion_query or {}))}
    if "mythology" in topics:
        if __package__:
            from .mythology import mythology_context
        else:
            from mythology import mythology_context
        return {"scene": scene, **mythology_context(root, actor, **(mythology_query or {}))}
    if "ecology" in topics:
        if __package__:
            from .ecology import ecology_context
        else:
            from ecology import ecology_context
        return {"scene": scene, **ecology_context(root, actor, **(ecology_query or {}))}
    if "advanced-magic" in topics:
        if __package__:
            from .advanced_magic import advanced_context
        else:
            from advanced_magic import advanced_context
        return {"scene": scene, **advanced_context(root, actor, observer=observer, **(advanced_query or {}))}
    if "magic-engineering" in topics:
        if __package__:
            from .magic_engineering import engineering_context
        else:
            from magic_engineering import engineering_context
        view = engineering_context(root, actor, observer=observer, **(engineering_query or {}))
        if observer in {"gm", "player"}:
            view["equipment"] = equipment_context(root, persona, observer=observer, expanded=True,
                                                  checkpoint=checkpoint)
        return {"scene": scene, **view}
    if "magic-education" in topics:
        if __package__:
            from .magic_education import education_context
        else:
            from magic_education import education_context
        return {"scene": scene, **education_context(root, actor, observer=observer, **(education_query or {}))}
    if "magic-progression" in topics:
        if __package__:
            from .magic_progression import progression_context
        else:
            from magic_progression import progression_context
        return {"scene": scene, **progression_context(root, observer=observer, subject=progression_subject)}
    if "spell-registry" in topics:
        if __package__:
            from .spell_registry import spell_context
        else:
            from spell_registry import spell_context
        return {"scene": scene, **spell_context(root, actor, observer=observer, **(spell_query or {}))}
    if "magic-taxonomy" in topics:
        if __package__:
            from .magic_context import build_magic_context
        else:
            from magic_context import build_magic_context
        return {"scene": scene, **build_magic_context(root, actor, observer=observer, **(magic_query or {}))}
    if "inventory" in topics or "equipment" in topics:
        if __package__:
            from .inventory_context import build_inventory_context
        else:
            from inventory_context import build_inventory_context
        if "equipment" in topics and observer not in {"gm", "player"}:
            return {"inventory": {}}
        views = build_inventory_context(root, persona, observer=observer, panels=inventory_panels,
                                        equipment_view=equipment_view or ("expanded" if "equipment" in topics else None),
                                        checkpoint=checkpoint)
        return {"scene": scene, **views}
    if "economy" in topics:
        if __package__:
            from .economy_context import build_economy_context
        else:
            from economy_context import build_economy_context
        return {"scene": scene, **build_economy_context(root, actor, observer=observer, account_ids=economy_accounts,
                                                        market_id=market)}
    data, index = read_capabilities(root)
    date = re.fullmatch(r"Year (\d+) Day (\d+)", checkpoint["date"])
    stamp = dict(year=int(date[1]), day=int(date[2]), time=checkpoint["time"]) if date else None
    entries = [dict(entry, owner_refs=[index[owner]["path"] for owner in entry["owner_ids"]])
               for entry in data["entries"] if not topics or set(entry["topics"]).intersection(topics)]
    owners = []
    for ident in entity_ids:
        require(ident in index and index[ident]["visibility"] != "gm-secret", "unknown or restricted scene owner")
        owner = index[ident]
        owners.append({key: owner[key] for key in ("id", "type", "title", "path")})
    character_profiles = []
    if (root / "state/characters/access.json").is_file():
        if __package__:
            from .character_context import directory
        else:
            from character_context import directory
        participants = set(participants)
        relevant = participants | set(entity_ids)
        if relevant:
            for row in directory(root)["people"]:
                if row["id"] in relevant:
                    character_profiles.append({key: row[key] for key in ("id", "name", "species", "profession", "source_refs")}
                                              | {"combat": row["sections"]["combat"], "social": row["sections"]["social"]})
    if "agency" in topics:
        if __package__:
            from .agency_context import agency_context
        else:
            from agency_context import agency_context
        public_persona = actor if actor in {"duskiel", "venom"} else None
        actors = [row["id"] for row in character_profiles if row["id"] != "duskiel"]
        return {"public_persona": public_persona,
                "agency": [agency_context(root, ident, persona=public_persona) for ident in actors]}
    result = dict(scene=scene, calendar=checkpoint_view(checkpoint), actor=actor, capabilities=entries, owners=owners, character_profiles=character_profiles,
                stats={"true_character": checkpoint["theron"], "equipped_defense": checkpoint["resources"]["equipped_defense"]}
                if actor in {"duskiel", "venom", "theron-ashvale"} else None,
                persona_policy=data["venom_policy"] if actor == "venom" else None,
                relationships=build_relationship_context(root, actor, participants, "player", stamp) if participants else None)
    return result



def unified(root, level, *, gm=False, subject="", section="", filters=None, offset=0,
            participants=(), library=None, exact=False):
    """The trusted caller selects scope. Public requests never use owner indexes."""
    if __package__:
        from .campaign_library import Library
        from .session_bridge import startup
    else:
        from campaign_library import Library
        from session_bridge import startup
    require(level in range(1, 6), "invalid detail level")
    if level <= 2:
        return startup(root, scene=level == 2, participants=participants) if gm is True else {"scope": "player-reviewed"}
    lib = library or Library(root, gm=gm)
    require(lib.gm == (gm is True), "wrong disclosure scope")
    if level == 3:
        require(section and section in lib.sections, "unknown system")
        guide = "guide:" + section
        return {"guidance": lib.dossier(guide) if guide in lib.rows else None,
                "references": lib.search(section, subject, filters=filters, offset=offset)}
    if level == 4:
        require(subject, "supply an exact name or ID")
        matches = lib.search(section, subject, exact=True, filters=filters, limit=100)
        if matches["total"] == 1:
            return lib.dossier(matches["results"][0]["id"])
        return matches
    return dict(sections=lib.sections, **lib.search(section, subject, filters=filters, offset=offset, exact=exact))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--play-context", choices=("public", "player", "gm"),
                        help="Compact integration context or single domain with --section")
    parser.add_argument("--accepted-revision", help="Verify a full accepted main SHA for the continuation or play context")
    parser.add_argument("--continuation", action="store_true", help="Print the local Session V continuation sheet")
    parser.add_argument("--level", type=int, choices=range(1, 6))
    parser.add_argument("--gm", action="store_true", help="Local trusted GM view only")
    parser.add_argument("--handoff", action="store_true")
    parser.add_argument("--section", default="")
    parser.add_argument("--find", default="")
    parser.add_argument("--exact", action="store_true")
    parser.add_argument("--filter", action="append", default=[], metavar="FIELD=VALUE")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("actor", nargs="?", choices=["duskiel", "venom", "theron-ashvale"])
    parser.add_argument("--topic", action="append", default=[])
    parser.add_argument("--equipment-view", choices=("compact", "expanded"))
    parser.add_argument("--entity", action="append", default=[])
    parser.add_argument("--participant", action="append", default=[])
    parser.add_argument("--discipline", help="Filter the public magic taxonomy")
    parser.add_argument("--ecology-subject", help="Filter known ecology by creature or species ID")
    parser.add_argument("--ecology-category", help="Filter ecology by record category")
    parser.add_argument("--ecology-location", help="Filter ecology by existing location ID")
    parser.add_argument("--myth", help="Filter mythology by exact record or claim ID")
    parser.add_argument("--religion", help="Filter religion context by exact reference or owner ID")
    parser.add_argument("--faction", help="Filter faction context by exact organization or authority ID")
    parser.add_argument("--weather-region", help="Established region ID for weather context or GM handoff")
    parser.add_argument("--weather-state", type=Path, help="Private saved weather state for the GM handoff")
    parser.add_argument("--culinary-section", default="rules")
    parser.add_argument("--culinary-subject", help="Exact culinary record or classification ID")
    parser.add_argument("--travel-section")
    parser.add_argument("--travel-subject")
    parser.add_argument("--quest-section")
    parser.add_argument("--quest-subject")
    parser.add_argument("--quest-region")
    parser.add_argument("--guild-subject")
    parser.add_argument("--guild-kind")
    parser.add_argument("--underworld-subject")
    parser.add_argument("--underworld-kind")
    parser.add_argument("--clothing-state", type=Path, help="Private clothing and exposure state for the GM handoff")
    args = parser.parse_args()
    if (args.weather_state or args.clothing_state) and not (
            args.gm and (args.handoff or args.play_context == "gm")):
        parser.error("private weather and clothing state require a trusted local GM context")
    if args.accepted_revision:
        if __package__:
            from .living_world_context import verify_accepted_revision
        else:
            from living_world_context import verify_accepted_revision
        verify_accepted_revision(ROOT, args.accepted_revision)
    if args.continuation:
        if __package__:
            from .living_world_context import continuation_sheet
        else:
            from living_world_context import continuation_sheet
        print(continuation_sheet(ROOT))
        return
    if args.play_context:
        if args.play_context == "gm" and not args.gm:
            parser.error("GM context requires explicit local --gm")
        if __package__:
            from .living_world_context import domain_context, essential_context, trusted_environment
        else:
            from living_world_context import domain_context, essential_context, trusted_environment
        if args.section:
            view = domain_context(ROOT, args.section, scope=args.play_context, persona=args.actor,
                                  startup_options={"weather_region": args.weather_region,
                                                   "weather_path": args.weather_state,
                                                   "clothing_path": args.clothing_state})
        else:
            env = (trusted_environment(ROOT, weather_path=args.weather_state, weather_region=args.weather_region)
                   if args.gm and args.play_context == "gm" and (args.weather_state or args.weather_region) else None)
            view = essential_context(ROOT, scope=args.play_context, persona=args.actor, environment=env)
        print(json.dumps(view, indent=2, ensure_ascii=False))
        return
    if args.handoff:
        if not args.gm:
            parser.error("handoff requires explicit local --gm")
        if __package__:
            from .session_bridge import handoff
        else:
            from session_bridge import handoff
        print(handoff(ROOT, weather_path=args.weather_state, weather_region=args.weather_region,
                      clothing_path=args.clothing_state))
        return
    if args.level:
        if args.actor:
            parser.error("use --filter persona=ID for reference search or actor --topic for scoped gameplay")
        print(json.dumps(unified(ROOT, args.level, gm=args.gm, section=args.section, subject=args.find,
                                 participants=args.participant, offset=args.offset, exact=args.exact,
                                 filters=dict(pair.split("=", 1) for pair in args.filter)), indent=2, ensure_ascii=False))
        return
    if not args.actor:
        parser.error("supply an actor or --level")
    print(json.dumps(build_context(ROOT, args.actor, args.topic, args.entity, args.participant,
                                   weather_region=args.weather_region,
                                   observer="gm" if args.gm and {"equipment", "combat-scene", "magic-engineering"}.intersection(args.topic)
                                   else None,
                                   equipment_view=args.equipment_view,
                                   magic_query={"discipline": args.discipline},
                                   ecology_query={"subject": args.ecology_subject, "location": args.ecology_location,
                                                  "category": args.ecology_category},
                                   mythology_query={"subject": args.myth},
                                   religion_query={"subject": args.religion},
                                   travel_query={"section": args.travel_section, "subject": args.travel_subject},
                                   quest_query={"section": args.quest_section, "subject": args.quest_subject,
                                                "region": args.quest_region},
                                   guild_query={"subject": args.guild_subject, "kind": args.guild_kind},
                                   underworld_query={"subject": args.underworld_subject, "kind": args.underworld_kind},
                                   faction_query={"subject": args.faction},
                                   culinary_query={"section": args.culinary_section,
                                                   "subject": args.culinary_subject, "gm": args.gm}),
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
