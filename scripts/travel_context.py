"""Exact travel disclosures and reference checks. No raw atlas or GM history export."""
from dataclasses import dataclass
from hashlib import sha256
from html import escape

if __package__:
    from .living_travel import EDGES
    from .travel_encounters import PROPOSED
    from .validate import read_json, repository_file, require
else:
    from living_travel import EDGES
    from travel_encounters import PROPOSED
    from validate import read_json, repository_file, require

SECTIONS = set(("location time journey destination route distance duration transport animal vehicle capacity "
                "cargo supplies weather terrain road services rules deadline leadership activity history "
                "encounter expenses participants arrival").split())


@dataclass(frozen=True)
class Disclosure:
    section: str
    subject: str
    text: str
    owner: str
    digest: str


def context(root, persona, *, section=None, subject=None, grants=()):
    if not persona or section not in SECTIONS or not subject:
        return []
    if subject == "current" and section in {"time", "location"}:
        cp = read_json(root / "state/checkpoint.json")
        active = cp.get("provenance", {}).get("wandering_bard", {}).get("active_persona")
        if active and active.casefold() == persona:
            return [cp["location"] if section == "location" else f'{cp["date"]} {cp["time"]}']
        return []
    results = []
    for observer, card in grants:
        if observer != persona or not isinstance(card, Disclosure) or (section, subject) != (card.section, card.subject):
            continue
        repository_file(root, card.owner, "travel disclosure")
        if sha256((root/card.owner).read_bytes()).hexdigest() == card.digest and card.text:
            results.append(card.text)
    return results


def render(root, persona, queries, grants=()):
    panels = []
    for section, subject in queries:
        values = context(root, persona, section=section, subject=subject, grants=grants)
        if values:
            body = "".join(f"<p>{escape(value)}</p>" for value in values)
            panels.append(f"<details><summary>{escape(section.title())}</summary>{body}</details>")
    return "\n".join(panels)


def validate_travel(root):
    store = root / "state/travel"
    schema = read_json(store / "schema.json")
    for group in ("records", "vocabulary"):
        for fields in schema[group].values():
            require(fields and len(fields) == len(set(fields)), "invalid travel fields")
    require(set(schema["vocabulary"]["status"]) == set(EDGES).union(*EDGES.values(), {"Historical"})
            and {"actual_destination_ref", "departure_time", "actual_arrival_time", "current_status"}
            <= set(schema["records"]["journey"]) and "volume_capacity" in schema["records"]["vehicle"]
            and "distance_verification_status" in schema["records"]["route"], "travel schema drift")
    refs = read_json(store / "references.json")
    indexed = {e["id"] for e in read_json(root / "index.json")["entries"]}
    require(len(refs) == len(set(refs)) and set(refs) <= indexed
            and {i for i in indexed if i.startswith("route-")} <= set(refs)
            and {"world-geography", "barrow", "bruno-thornroot", "sovereign-expedition-wagon",
                 "road-encounter-system", "darker-world-simulation"} <= set(refs), "missing travel owner")
    review = read_json(store / "encounter-review.json")
    require(review["comparison_only"] is True and review["upper_bounds"] == list(map(list, PROPOSED))
            and review["authority"] == "entities/rules/road-encounter-system.md", "proposal cannot replace rules")
    seen = set()
    for row in read_json(store / "history-audit.json"):
        key = row["historical_journey_id"]
        require(set(row) == set(schema["records"]["history"]) and key and key not in seen
                and row["verification_status"] == "partial" and row["source_refs"]
                and row["supported_distance"] is None, "invalid historical travel evidence")
        for source in row["source_refs"]:
            repository_file(root, source, "journey evidence")
        seen.add(key)
    require(len(seen) >= 10, "lost travel history")
