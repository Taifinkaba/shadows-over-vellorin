"""Validate the public VLRS store, then replay its evidence ledger."""
import argparse
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

if __package__:
    from .validate import read_json, repository_file
    from .relationships import ATTRIBUTES, DOMAINS, ROMANTIC, TIERS, after_scene, bounds, campaign_minutes, eligible, require, score
    from .relationship_events import COLLECTIONS, replay_relationship_events, validate_detail
else:
    from validate import read_json, repository_file
    from relationships import ATTRIBUTES, DOMAINS, ROMANTIC, TIERS, after_scene, bounds, campaign_minutes, eligible, require, score
    from relationship_events import COLLECTIONS, replay_relationship_events, validate_detail

STORE = "state/relationships"
GROUP_ATTRIBUTES = {"morale", "battlefield_coordination", "leadership_confidence", "professional_trust",
                    "social_cohesion", "conflict_management"}
DIMENSIONS = {"sociability", "openness", "agreeableness", "courage", "ambition", "empathy",
              "impulsiveness", "independence", "patience", "playfulness"}
PRIVATE_KEYS = {"canonical_identity", "canonical_identity_id", "identity_mapping", "secret_mapping", "private_payload"}
PUBLIC_VISIBILITIES = {"player_known", "observed", "suspected"}


def audit_public(value, root):
    """Validate claim visibility and evidence links recursively before any export."""
    if isinstance(value, dict):
        require(not (value.keys() & PRIVATE_KEYS), "private identity mapping in public relationship store")
        if "visibility" in value:
            require(value["visibility"] in PUBLIC_VISIBILITIES, "hidden or invalid public claim")
        for key, child in value.items():
            if key in {"source_refs", "discovery_refs", "player_authorization_refs", "eligibility_source_refs",
                       "transfer_source_refs", "outcome_refs", "field_trial_refs"}:
                require(isinstance(child, list), f"{key} must be a list")
                for ref in child:
                    path = repository_file(root, ref, key)
                    if ref.startswith("entities/"):
                        header = path.read_text().split("---", 2)[1]
                        require("visibility: gm-secret" not in header, "secret evidence reference in public store")
            audit_public(child, root)
    if isinstance(value, list):
        for child in value:
            audit_public(child, root)


def check_schema(schema, data, label):
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, f"{label}: {error.message if error else ''}")


def validate_direction(direction, participants, profiles, roles):
    source, target = direction["source_id"], direction["target_ref"]
    require({source, target} == set(participants), "direction participant mismatch")
    require(direction["player_controlled"] == (source in roles["player_controlled_refs"]),
            "player agency flag differs from registry")
    attrs = direction["attributes"]
    require(set(attrs) == ATTRIBUTES, "direction requires all eight independent attributes")
    for attribute, value in attrs.items():
        score(value, *bounds(attribute))
    nonapplicable = set(direction["non_applicable_attributes"])
    require(nonapplicable <= ATTRIBUTES and all(attrs[key] is None for key in nonapplicable),
            "invalid or assessed non-applicable attribute")
    romance_available = eligible(profiles.get(source)) and eligible(profiles.get(target))
    require(romance_available or all(attrs[key] is None for key in ROMANTIC),
            "romance or attraction requires verified adult sapience on both sides")
    if {source, target} & set(roles["animal_refs"]):
        require(ROMANTIC <= nonapplicable, "animals require inapplicable romance and attraction")
    compat = direction["compatibility"]
    require(set(compat) == DOMAINS, "compatibility domains required")
    for domain, assessment in compat.items():
        if assessment is not None:
            require(assessment["tier"] in TIERS and assessment.get("factors"), "compatibility requires supporting factors")
            require(domain != "romantic" or romance_available, "romantic compatibility unavailable")
    for value in direction["satisfaction"].values():
        score(value, 1, 5)
    require(direction["satisfaction"].get("romantic") is None or romance_available,
            "romantic satisfaction requires verified adult sapience")
    for field in ("last_interaction_at", "last_assessment_at", "last_meaningful_event_at"):
        campaign_minutes(direction.get(field))
    if direction["first_impression"] is not None:
        impression = direction["first_impression"]
        score(impression["score"], -20, 20)
        require(impression["source_refs"] and impression["evidence"], "first impression requires observable evidence")
        campaign_minutes(impression.get("occurred_at"))
    for value in direction["companionship"].values():
        score(value, 0, 100)


def load_store(root, *, as_of=None):
    root = Path(root)
    entities = {entry["id"]: entry for entry in read_json(root / "index.json")["entries"]}
    registry = read_json(root / STORE / "registry.json")
    require(registry["schema_version"] == 1, "unsupported VLRS registry version")
    public_identities = registry["public_identity_refs"]
    require(set(public_identities).isdisjoint(entities), "public perception ref collides with an entity")
    participants = {key for key, e in entities.items() if e["type"] in {"characters", "creatures"}}
    participants.update(public_identities)
    for key in ("player_controlled_refs", "animal_refs"):
        require(set(registry[key]) <= participants, f"unknown reference in {key}")
    schemas = {kind: read_json(root / STORE / "schema" / f"{kind}.schema.json")
               for kind in ("relationship", "social-profile", "relationship-event", "group-cohesion")}

    def rows(paths, kind, id_key):
        result = {}
        for ref in paths:
            require(ref.startswith(STORE + "/"), "relationship data path outside store")
            payload = read_json(repository_file(root, ref, "relationship data"))
            for row in payload if isinstance(payload, list) else [payload]:
                check_schema(schemas[kind], row, kind)
                audit_public(row, root)
                ident = row[id_key]
                require(ident not in result, f"duplicate {kind} ID: {ident}")
                result[ident] = row
        return result

    profiles = rows(registry["profiles"], "social-profile", "character_id")
    for ident, profile in profiles.items():
        require(ident in participants and profile["source_refs"], "unknown or unsourced social profile")
        require(set(profile["personality_dimensions"]) == DIMENSIONS, "personality dimensions differ")
        for value in profile["personality_dimensions"].values():
            score(value, 0, 100)
        require(profile["romantic_eligibility"] != "verified-adult-sapient" or eligible(profile),
                "romantic eligibility requires maturity evidence")
        if ident in registry["animal_refs"]:
            require(not eligible(profile), "ordinary animals cannot be romantically eligible")
    records = rows(registry["records"], "relationship", "relationship_id")
    perceptions = set()
    pairs = set()
    for record in records.values():
        pair = frozenset(record["participants"])
        require(len(pair) == 2 and pair <= participants and pair not in pairs, "invalid or duplicate relationship pair")
        pairs.add(pair)
        require(not record["event_refs"], "baselines may not preload ledger event IDs")
        require(record["source_refs"], "relationship requires source evidence")
        campaign_minutes(record["established_at"])
        for direction in record["directions"]:
            ident = direction["perception_id"]
            require(ident not in perceptions, "duplicate perception ID")
            perceptions.add(ident)
            require(not direction["sentiments"], "sentiments require a ledger cause")
            validate_direction(direction, pair, profiles, registry)
        for collection in COLLECTIONS:
            values = record[collection]
            require(len({value["id"] for value in values}) == len(values), "duplicate relationship detail ID")
            for value in values:
                validate_detail(value, collection, pair)
    events = rows(registry["events"], "relationship-event", "event_id")
    for event in events.values():
        require(event["initiator_ref"] is None or event["initiator_ref"] in participants, "unknown event initiator")
        if event["location_ref"] is not None:
            require(entities.get(event["location_ref"], {}).get("type") == "locations", "unknown event location")
    current = replay_relationship_events(records, events.values())
    for record in current.values():
        for direction in record["directions"]:
            validate_direction(direction, record["participants"], profiles, registry)
    groups = rows(registry["groups"], "group-cohesion", "group_id")
    for ident, group in groups.items():
        faction = entities.get(ident, {})
        require(faction.get("type") == "factions" and faction["path"] == group["membership_source_ref"],
                "group membership must use its faction authority")
        path = repository_file(root, faction["path"], "group membership authority")
        marker = "## VLRS membership references"
        require(marker in path.read_text(), "faction lacks explicit membership references")
        membership = path.read_text().split(marker, 1)[1].split("\n\n", 2)[1].split()
        require(set(group["assessed_members"]) <= set(membership) <= participants,
                "group assessment includes a nonmember")
        require(set(group["attributes"]) == GROUP_ATTRIBUTES, "group attributes differ")
        require(all(value is None for value in group["attributes"].values()) or group["field_trial_refs"],
                "group assessments require field evidence")
        for value in group["attributes"].values():
            score(value, 0, 100)
        campaign_minutes(group["last_assessed_at"])
    if as_of is not None:
        selected = {key: value for key, value in events.items() if not after_scene(value.get("known_since") or value["occurred_at"], as_of)}
        current = replay_relationship_events(records, selected.values())
        events = selected
    return registry, profiles, current, events, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        _, profiles, records, events, groups = load_store(args.root)
    except (ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"VLRS valid: {len(profiles)} profiles, {len(records)} relationships, {len(events)} events, {len(groups)} groups")
    return 0


if __name__ == "__main__":
    sys.exit(main())
