"""Targeted player-known relationship context and independently closed panels."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import sys
from typing import Protocol

if __package__:
    from .relationships import campaign_minutes, describe_attribute, evaluate_sentiment_expiration, relationship_review, require
    from .validate_relationships import load_store
else:
    from relationships import campaign_minutes, describe_attribute, evaluate_sentiment_expiration, relationship_review, require
    from validate_relationships import load_store

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {
    "Personal relationships": {"social", "hostile"}, "Party relationships": {"adventuring"},
    "Family relationships": {"family"}, "Romantic relationships": {"romance"},
    "Professional relationships": {"professional"}, "Animal and spirit companionship": {"companionship", "magical"},
}
PLAYER_VISIBLE = {"player_known", "observed", "suspected"}


class PrivateRelationshipStorage(Protocol):
    """External implementations must authenticate and authorize each requesting GM."""

    def authorized_context(self, actor_id: str, participants: tuple[str, ...], campaign_date: dict) -> dict:
        ...


def visible(row):
    return row.get("visibility") in PLAYER_VISIBLE


def readable(row, text_key):
    text = row[text_key]
    return "Unconfirmed: " + text if row["visibility"] == "suspected" else text


def build_relationship_context(root, actor_id, participant_refs, knowledge_scope, campaign_date,
                               *, private_storage=None):
    require(knowledge_scope in {"player", "authorized-gm"}, "unknown knowledge scope")
    if knowledge_scope == "authorized-gm":
        require(private_storage is not None, "authorized private relationship storage unavailable")
        return private_storage.authorized_context(actor_id, tuple(participant_refs), campaign_date)
    registry, profiles, current, events, groups = load_store(root)
    index = json.loads((Path(root) / "index.json").read_text())
    names = {e["id"]: e["title"] for e in index["entries"]
             if e["type"] in {"characters", "creatures"} and e["visibility"] != "gm-secret"}
    names.update(registry["public_identity_refs"])
    relevant = set(participant_refs) | {actor_id}
    require(relevant <= names.keys(), "unknown or restricted scene participant")
    summary = {name: [] for name in CATEGORIES}
    summary.update({name: [] for name in ("Current sentiments", "Agreements and promises", "Relationship history", "Group cohesion")})
    descriptions, profile_summary = [], []
    now = campaign_minutes(campaign_date)
    for ident in sorted(relevant - {actor_id}):
        profile = profiles.get(ident)
        if profile and visible(profile) and profile["visibility"] != "suspected":
            profile_summary.append({"name": names[ident], "traits": profile.get("personality_traits", []),
                                    "ambitions": profile.get("ambitions", []), "source_refs": profile["source_refs"]})
    for record in current.values():
        if not set(record["participants"]) <= relevant:
            continue
        label = " / ".join(names[ident] for ident in record["participants"])
        statuses = [readable(row, "terms") for row in record["formal_statuses"] if visible(row)]
        details = [row for key in ("agreements", "promises", "boundaries", "gifts", "favors")
                   for row in record[key] if visible(row)]
        available = []
        for direction in record["directions"]:
            if not visible(direction):
                continue
            attributes = {
                attr: describe_attribute(attr, value) for attr, value in direction["attributes"].items()
                if value is not None and direction["visibility"] != "suspected"
            }
            observations = [readable(row, "description") for row in direction["qualitative_evidence"] if visible(row)]
            sentiments = [row for row in direction["sentiments"] if visible(row)]
            summary["Current sentiments"].extend(
                f'{label}: {readable(row, "type")}' for row in sentiments
                if evaluate_sentiment_expiration(row, campaign_date) == "active")
            impression = direction["first_impression"]
            available.append({"observer": names[direction["source_id"]], "perceived": names[direction["target_ref"]],
                              "observations": observations[:4], "assessed_attributes": attributes,
                              "assessment": "Assessed attributes shown" if attributes else "Unassessed",
                              "first_impression": readable(impression, "evidence") if impression and visible(impression) else None,
                              "reviews": relationship_review(direction, details, sentiments, campaign_date),
                              "last_interaction_at": direction["last_interaction_at"]})
        for section, categories in CATEGORIES.items():
            if categories.intersection(record["relationship_categories"]) and (statuses or any(d["observations"] for d in available)):
                evidence = statuses or next(d["observations"] for d in available if d["observations"])
                summary[section].append(label + " — " + evidence[0])
        summary["Agreements and promises"].extend(
            f'{label}: {row["status"]} — {readable(row, "terms")}' for row in details)
        history = [{"description": readable(events[ident], "description"), "date": events[ident]["occurred_at"],
                    "source_refs": events[ident]["source_refs"]}
                   for ident in record["event_refs"] if visible(events[ident]) and
                   not after_scene(events[ident]["occurred_at"], campaign_date, now)]
        for entry in history[-3:]:
            date = entry["date"]
            date_label = f'Year {date["year"]}, Day {date["day"]} · ' if date else ""
            summary["Relationship history"].append(f'{label} — {date_label}{entry["description"]}')
        if statuses or any(d["observations"] or d["assessed_attributes"] for d in available) or history or details:
            descriptions.append({"participants": label, "statuses": statuses, "directions": available,
                                 "history": history[-3:], "source_refs": record["source_refs"]})
    for group in groups.values():
        if visible(group) and len(set(group["assessed_members"]) & relevant) >= 2:
            summary["Group cohesion"].extend(group["strengths"])
    return {"profiles": profile_summary, "relationships": descriptions, "panels": summary,
            "player_agency": "Use observable actions and explicit player statements. NPC judgment remains independent."}



def after_scene(stamp, campaign_date, now):
    if stamp is None or campaign_date is None:
        return False
    event_day = stamp["year"], stamp["day"]
    scene_day = campaign_date["year"], campaign_date["day"]
    if event_day != scene_day:
        return event_day > scene_day
    actual = campaign_minutes(stamp)
    return actual is not None and now is not None and actual > now


def render_relationship_panels(panels):
    blocks = []
    for title in (*CATEGORIES, "Current sentiments", "Agreements and promises", "Relationship history", "Group cohesion"):
        lines = panels.get(title, [])
        if lines:
            items = "".join(f"<li>{escape(line)}</li>" for line in lines)
            blocks.append(f"<details><summary>{title}</summary><ul>{items}</ul></details>")
    return "\n\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actor")
    parser.add_argument("participants", nargs="+")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--panels", action="store_true")
    args = parser.parse_args()
    try:
        checkpoint = json.loads((args.root / "state/checkpoint.json").read_text())
        date = re.fullmatch(r"Year (\d+) Day (\d+)", checkpoint["date"])
        stamp = {"year": int(date[1]), "day": int(date[2]), "time": checkpoint["time"]} if date else None
        context = build_relationship_context(args.root, args.actor, args.participants, "player", stamp)
        print(render_relationship_panels(context["panels"]) if args.panels else json.dumps(context, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
