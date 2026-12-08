"""Retrieve reviewed NPC agency without running decisions or exposing hidden knowledge."""
import argparse
import json
from pathlib import Path
import re

if __package__:
    from .agency import ROOT, STORE, PRIVATE
    from .character_context import directory
    from .relationships import describe_attribute, evaluate_sentiment_expiration
    from .validate import read_json, require
    from .validate_relationships import load_store
else:
    from agency import ROOT, STORE, PRIVATE
    from character_context import directory
    from relationships import describe_attribute, evaluate_sentiment_expiration
    from validate import read_json, require
    from validate_relationships import load_store

DISCLOSED = {"player_known", "observed"}


def agency_context(root, actor, *, persona=None, catalog=None):
    root = Path(root)
    catalog = directory(root) if catalog is None else catalog
    person = next((row for row in catalog["people"] if row["id"] == actor and row["kind"] != "public-perception"), None)
    policy = read_json(root / "state/relationships/registry.json")
    require(person is not None and actor not in policy["player_controlled_refs"], "actor has no reviewed NPC agency context")
    require(persona is None or persona in policy["public_identity_refs"], "use an independently reviewed public perception")
    data = read_json(root / STORE / "registry.json")
    explicit = next((row for row in data["profiles"] if row["actor_id"] == actor), {})
    social = person["sections"]["social"]
    notes = {field: value for field, value in explicit.items() if field not in PRIVATE}
    response = {"actor_id": actor, "public_name": person["name"], "public_personality": social.get("personality_traits", []),
                "long_term_ambitions": social.get("ambitions", []),
                "source_reference": notes, "scene_locations": person["locations"],
                "availability": "unverified", "available_resources": None,
                "activities": [r for r in data["activities"] if actor in r["actor_ids"] and r["visibility"] == "reviewed-reference"],
                "perception": None}
    if persona is None:
        return response
    checkpoint = read_json(root / "state/checkpoint.json")
    parsed = re.fullmatch(r"Year (\d+) Day (\d+)", checkpoint["date"])
    stamp = dict(year=int(parsed[1]), day=int(parsed[2]), time=checkpoint["time"]) if parsed else None
    _, _, records, _, _ = load_store(root, as_of=stamp)
    perception = {"public_handle": persona, "observed_direction": []}
    for record in records.values():
        if set(record["participants"]) != {actor, persona}:
            continue
        for direction in record["directions"]:
            if direction["source_id"] != actor or direction["target_ref"] != persona or direction["visibility"] not in DISCLOSED:
                continue
            attributes = {key: describe_attribute(key, val) for key, val in direction["attributes"].items() if val is not None}
            sentiments = [item["type"] for item in direction["sentiments"] if item["visibility"] in DISCLOSED
                          and evaluate_sentiment_expiration(item, stamp) == "active"]
            boundaries = [item["terms"] for item in record["boundaries"] if item["visibility"] in DISCLOSED
                          and item.get("source_id") == actor and set(item["participants"]) == {actor, persona}]
            perception["observed_direction"].append({"attributes": attributes, "sentiments": sentiments,
                                                      "boundaries": boundaries})
    response["perception"] = perception
    return response


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actor")
    parser.add_argument("--persona")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(agency_context(args.root, args.actor, persona=args.persona), indent=2, ensure_ascii=False))
