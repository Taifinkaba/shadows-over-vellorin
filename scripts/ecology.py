"""Evidence-scoped ecology, bestiary queries and future-play receipt checks."""
from dataclasses import dataclass, replace
import json

if __package__:
    from .agency import tick
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, repository_file, require
else:
    from agency import tick
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, repository_file, require

DIRECTORY = "state/ecology"
KINDS = {"individual", "true-dragon", "encounter-reference", "domestic-group",
         "construct", "legion-member", "historical-alias", "unresolved", "reference-directory"}


def ecology_file(root, name):
    return read_json(root / DIRECTORY / f"{name}.json")


def lineage_rows(root, path):
    source = repository_file(root, path, "species authority").read_text()
    return json.loads(source.split("```json\n", 1)[1].split("```", 1)[0])["lineages"]


@dataclass(frozen=True)
class Population:
    scope: str
    evidence: str
    count: int | None = None
    lower: int | None = None
    upper: int | None = None

    def validate(self):
        values = (self.count, self.lower, self.upper)
        require(self.scope and all(v is None or (type(v) is int and v >= 0) for v in values),
                "invalid population scope or quantity")
        if self.evidence == "exact":
            require(self.count is not None and self.lower is self.upper is None, "exact census needs an exact count")
        elif self.evidence == "estimated":
            require(self.count is None and self.lower is not None and self.upper is not None and self.lower <= self.upper,
                    "estimated census requires ordered bounds")
        else:
            require(self.evidence == "unknown" and all(v is None for v in values),
                    "unknown census cannot carry a count")


def assess_encounter(*, supported_presence, observed_behavior, eligible, actual_scene):
    """Route a supported observation without creating an encounter or assuming hostility."""
    if actual_scene is not True or eligible is not True or supported_presence is not True:
        return "unconfirmed"
    if observed_behavior in {"avoidance", "feeding", "resting", "curiosity", "social", "defensive"}:
        return "observation"
    if observed_behavior == "attacking":
        return "combat-review"
    return "behavior-unconfirmed"


def assess_hunt(target, *, present, access, authorized_play):
    """Access is determined by the jurisdiction and actual holder of rights."""
    return (authorized_play is True and present is True and access in {"lawful", "granted"}
            and target["record_kind"] in {"individual", "encounter-reference"}
            and target["sapience"] == "non-sapient" and target["domestic"] is False)


def assess_load(*, weight, capacity, fit, condition, terrain):
    """Compare a documented total payload with the applicable individual limit."""
    if weight is None or capacity is None or None in (fit, condition, terrain):
        return "unassessed"
    require(type(weight) in {int, float} and type(capacity) in {int, float}
            and 0 <= weight < float("inf") and 0 <= capacity < float("inf"), "invalid payload or capacity")
    return "supported" if weight <= capacity and fit is condition is terrain is True else "unsupported"


@dataclass(frozen=True)
class Outcome:
    event_id: str
    claim_id: str
    kind: str
    subject: str
    actor: str
    owner_path: str
    evidence: tuple[str, ...]
    sequence: int
    timestamp: tuple
    material: str | None = None
    unit: str | None = None
    quantity: int | None = None
    specimen: str | None = None


EVENT_TYPES = {
    "observation": {"discovery", "ecological-development", "travel-encounter"},
    "mortality": {"death"},
    "harvest": {"inventory-transfer", "ecological-development"},
    "population": {"ecological-development"},
    "capture": {"inventory-transfer", "ecological-development"},
    "processing": {"inventory-transfer", "ecological-development"},
    "sale": {"financial-transaction"},
    "training": {"ecological-development"},
    "companionship": {"relationship-development"},
    "treatment": {"injury", "ecological-development"},
    "habitat": {"ecological-development"},
}


def stage_outcome(receipt, *, authorized_play, resolved, previous=(), verified_evidence=(),
                  harvest_access=None, remains_condition=None, supported_yield=None, tools_ready=False,
                  elapsed=None, target=None):
    require(authorized_play is True and resolved is True and receipt.kind in EVENT_TYPES,
            "ecology changes require a resolved authorized play outcome")
    at = dict(zip(("year", "day", "time"), receipt.timestamp))
    require(receipt.event_id and receipt.claim_id and receipt.subject and receipt.actor and receipt.owner_path
            and type(receipt.sequence) is int and receipt.sequence > 0 and len(receipt.timestamp) == 3
            and tick(at) is not None and receipt.evidence and set(receipt.evidence) <= set(verified_evidence),
            "ecology receipt lacks identity or verified evidence")
    require(all(r.event_id != receipt.event_id and r.claim_id != receipt.claim_id and r.sequence < receipt.sequence
                for r in previous), "duplicate or out-of-order ecology receipt")
    if receipt.kind == "mortality":
        require(receipt.specimen and all(r.kind != "mortality" or r.specimen != receipt.specimen for r in previous),
                "mortality requires a distinct specimen with no previous death")
    if receipt.kind == "harvest":
        require(target is not None and target["sapience"] == "non-sapient" and target["record_kind"] in
                {"individual", "encounter-reference", "domestic-group"}, "harvest requires an identified eligible biological target")
        require(harvest_access in {"lawful", "granted"} and remains_condition == "usable"
                and type(elapsed) is int and elapsed > 0 and tools_ready is True, "harvest prerequisites are unverified")
        require(receipt.specimen and receipt.material and receipt.unit and type(receipt.quantity) is int
                and type(supported_yield) is int and receipt.quantity > 0, "harvest requires a supported batch")
        claimed = [r for r in previous if r.kind == "harvest" and r.specimen == receipt.specimen
                   and r.material == receipt.material]
        require(all(r.unit == receipt.unit for r in claimed)
                and sum(r.quantity for r in claimed) + receipt.quantity <= supported_yield,
                "harvest exceeds remaining verified material")
    else:
        require(receipt.quantity is receipt.material is receipt.unit is None, "material batches require a harvest receipt")
    return receipt


def apply_population(census, delta, *, receipt, elapsed, source, reason, estimate=None):
    census.validate()
    require(receipt.kind == "population" and receipt.subject == census.scope and source in receipt.evidence
            and reason in {"reproduction", "mortality", "migration", "intervention", "predation"}
            and type(elapsed) is int and elapsed > 0 and type(delta) is int, "unsourced population change")
    if census.evidence == "unknown":
        return census
    if census.evidence == "estimated":
        require(estimate is not None and estimate.scope == census.scope and estimate.evidence == "estimated",
                "estimated population requires a revised supported range")
        estimate.validate()
        return estimate
    result = replace(census, count=census.count + delta)
    result.validate()
    return result


def reconcile_outcome(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    matches = [e for e in registry["events"][len(previous["events"]):] if e["event_id"] == receipt.event_id]
    require(len(matches) == 1, "ecology receipt requires one new shared event")
    event = matches[0]
    changes = (*event["state_changes"], *event["resource_changes"])
    require(event["confirmation_status"] == "confirmed" and event["visibility"] != "public"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["event_type"] in EVENT_TYPES[receipt.kind]
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and receipt.subject in event["affected_entity_ids"]
            and set(receipt.evidence) <= set(event["source_refs"])
            and any(c["claim_id"] == receipt.claim_id and c["owner_path"] == receipt.owner_path for c in changes),
            "shared event disagrees with ecology receipt")
    references = {"harvest": "inventory_transaction_refs", "processing": "inventory_transaction_refs",
                  "sale": "financial_transaction_refs", "companionship": "relationship_event_refs"}
    if receipt.kind in references:
        require(bool(event[references[receipt.kind]]), "ecology receipt requires the original subsystem transaction")
    return receipt


def ecology_context(root, persona, *, viewer="public", subject=None, location=None, category=None,
                    biome=None, rank=None, offset=0, grants=(), review=False):
    """Project a compact scoped view; grant pairs are supplied by the trusted caller."""
    result = {"actor": persona, "creatures": [], "species": [], "observations": [], "proposals": [], "materials": [], "animal_routes": []}
    require(type(offset) is int and offset >= 0, "invalid ecology result offset")
    if not any((subject, location, category, biome, rank)):
        return result
    data = ecology_file(root, "bestiary")
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    gm = viewer == "gm"
    authorized = {(who, ref) for who, ref in grants if who == persona and viewer in {"player", "professional"}}
    if review and gm and subject:
        result["proposals"] = [r for r in ecology_file(root, "proposals")["candidates"] if r["id"] == subject]
    observations = [r for r in ecology_file(root, "habitats")["observations"] if gm or
                    (persona, f"observation:{r['location_id']}:{r['creature_id']}") in authorized]
    habitat_query = bool(location or biome)
    matching_observations = [r for r in observations if (not location or r["location_id"] == location)
                             and (not biome or r["site_type"] == biome)]
    matches = {r["creature_id"] for r in matching_observations} if habitat_query else set()
    ranked = {r["creature_id"] for r in data["stat_audit"] if r["rank"] == rank} if rank and gm else set()
    for row in data["creatures"]:
        creature = row["creature_id"]
        source = index[creature]
        visible = source["visibility"] == "public" or (gm and source["visibility"] != "gm-secret") or (
            source["visibility"] != "gm-secret" and ((persona, creature) in authorized or creature in matches))
        if not visible or (subject and subject not in (creature, row["species_ref"])) or (habitat_query and creature not in matches) or (rank and creature not in ranked):
            continue
        if category and category not in {row["record_kind"],
                                         "domestic" if row["domestic"] else None,
                                         "companion" if row["named_companion"] else None}:
            continue
        fields = row if gm else {k: row[k] for k in ("creature_id", "record_kind", "species_ref")}
        result["creatures"].append({**fields, "title": source["title"]})
    result["next_offset"] = offset + 12 if len(result["creatures"]) > offset + 12 else None
    result["creatures"] = result["creatures"][offset:offset + 12]
    visible_ids = {row["creature_id"] for row in result["creatures"]}
    result["observations"] = [r for r in matching_observations if r["creature_id"] in visible_ids][:12]
    if not gm:
        result["observations"] = [{k: r[k] for k in ("location_id", "creature_id", "evidence")}
                                  for r in result["observations"]]
    if gm:
        result["stat_audit"] = [r for r in data["stat_audit"] if r["creature_id"] in visible_ids]
        result["animal_routes"] = [r for r in data["domestic_and_companion_routes"] if r["creature_id"] in visible_ids]
        result["materials"] = [r for r in data["material_routes"] if subject and
                               (r["id"] == subject or r["origin"] == subject)]
        if subject:
            lineages = lineage_rows(root, data["species_authority"])
            result["species"] = [r for r in lineages if r["id"] == subject and
                                 (review or r["canon_existence"] == "confirmed")]
    for row in data["species_evidence"]:
        linked = sorted(visible_ids & set(row["record_refs"]))
        if linked:
            result["species"].append({**row, "record_refs": linked})
    return result


def validate_ecology(root):
    from jsonschema import Draft202012Validator

    data = ecology_file(root, "bestiary")
    habitats = ecology_file(root, "habitats")
    design = ecology_file(root, "proposals")
    require(all(x["schema_version"] == 1 for x in (data, habitats, design)), "invalid ecology schema version")
    schema = ecology_file(root, "schema")
    Draft202012Validator.check_schema(schema)
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    creatures = {r["creature_id"]: r for r in data["creatures"]}
    expected = {k for k, v in index.items() if v["type"] == "creatures"}
    require(len(creatures) == len(data["creatures"]) and set(creatures) == expected, "incomplete creature audit")
    lineages = lineage_rows(root, data["species_authority"])
    require(data["lineage_ids"] == sorted(r["id"] for r in lineages), "lineage authority crosswalk is stale")
    species = {r["species_id"]: r for r in data["species_evidence"]}
    require(len(species) == len(data["species_evidence"]), "duplicate ecology species reference")
    candidates = {r["id"]: r for r in design["candidates"]}
    require(len(candidates) == len(design["candidates"]) == 12
            and not (species.keys() | creatures.keys()) & candidates.keys(), "proposal entered an active ecology directory")
    for row in candidates.values():
        require(set(row) == {"id", "name", "rank", "hp", "mp", "defense", "status", "review"}
                and row["status"] == "prospective" and row["rank"] in {"F", "E", "D", "C", "B"}
                and all(row[k] is None or type(row[k]) is int and row[k] >= 0 for k in ("hp", "mp", "defense")),
                "invalid prospective wildlife record")
    for identifier, row in creatures.items():
        owner = index[identifier]
        require(row["record_kind"] in KINDS and row["source_ref"] == owner["path"]
                and owner["visibility"] != "gm-secret", "invalid ecology creature owner")
        repository_file(root, row["source_ref"], "creature owner")
        require(row["species_ref"] is None or (row["species_ref"] in species
                and identifier in species[row["species_ref"]]["record_refs"]), "invalid creature species routing")
        if row["record_kind"] == "historical-alias":
            require(row["identity_owner"] in creatures and row["identity_owner"] != identifier
                    and creatures[row["identity_owner"]]["record_kind"] == "individual"
                    and not row["domestic"] and not row["named_companion"], "invalid historical alias")
        else:
            require(row["identity_owner"] is None, "non-alias ecology record merges identities")
        require(row["sapience"] in {"sapient", "non-sapient", "unknown"}
                and (not row["domestic"] or row["sapience"] != "sapient"), "invalid domestic/sapience classification")
    dragons = read_json(root / "state/magic/advanced-references.json")["dragons"]
    dragon_ids = {r["dragon_id"] for r in dragons if "historical" not in r["status"]}
    require(dragon_ids == {i for i, r in creatures.items() if r["record_kind"] == "true-dragon"}
            and all(creatures[i]["species_ref"] == "true-dragon" and creatures[i]["sapience"] == "sapient"
                    and not creatures[i]["domestic"] for i in dragon_ids), "True Dragon boundary changed")
    for identifier, item in species.items():
        require(item["record_refs"] and len(item["record_refs"]) == len(set(item["record_refs"]))
                and all(ref in creatures and creatures[ref]["species_ref"] == identifier for ref in item["record_refs"])
                and item["canon_existence"] == "confirmed-presence"
                and item["population_evidence"] == "unknown"
                and item["mechanical_certification"] == "owner-scoped", "species evidence cannot confer active mechanics")
    seen = set()
    for row in habitats["observations"]:
        site = index.get(row["location_id"], {})
        creature = creatures.get(row["creature_id"], {})
        key = row["location_id"], row["creature_id"]
        require(key not in seen and site.get("type") == "locations" and site["path"] == row["location_ref"]
                and site["visibility"] != "gm-secret" and creature.get("source_ref") == row["source_ref"]
                and row["visibility"] == "gm-reference" and row["evidence"] == "historical" and row["population"] is None
                and (row["atlas_feature"] is None or isinstance(row["atlas_feature"], str)), "unsupported ecological observation")
        seen.add(key)
    for row in habitats["history"]:
        require(row["usage"] == "read-only-history" and creatures[row["creature_id"]]["source_ref"] == row["source_ref"],
                "historical ecology must point to an existing owner")
    for row in data["stat_audit"]:
        require(creatures[row["creature_id"]]["source_ref"] == row["source_ref"]
                and row["rank"] in {None, "F", "E", "D", "C", "C+", "B", "B+", "A", "A+", "S", "S+"}
                and all(row[k] is None or type(row[k]) is int and row[k] >= 0 for k in ("hp", "mp", "defense")),
                "invalid audited creature statistics")
    for row in data["name_reviews"]:
        require(row["status"] == "unsupported-alias" and row["origin_status"] == "proposed-dungeon-design",
                "proposed creature alias cannot replace an owner")
        repository_file(root, row["source_ref"], "dungeon design owner")
    for row in data["identity_reviews"]:
        require(set(row["refs"]) <= creatures.keys(), "review has unknown individual")
    for value in data["related_owners"].values():
        for path in value if isinstance(value, list) else [value]:
            repository_file(root, path, "ecology cross-system owner")
    inventory = {r["reference_id"]: r for r in read_json(root / "state/inventory/references.json")["references"]}
    route_ids = set()
    for row in data["domestic_and_companion_routes"]:
        creature_id = row["creature_id"]
        require(creature_id not in route_ids and creatures[creature_id]["source_ref"] == row["source_ref"]
                and all(i in inventory and inventory[i]["authority_id"] == creature_id for i in row["inventory_refs"]),
                "invalid animal custody or equipment route")
        for path in row["relationship_refs"]:
            repository_file(root, path, "animal relationship owner")
        route_ids.add(creature_id)
    require(route_ids == {i for i, r in creatures.items() if r["domestic"] or r["named_companion"] or i == "alpha"},
            "incomplete domestic and companion routes")
    materials = set()
    for row in data["material_routes"]:
        require(row["id"] not in materials and row["origin"] in creatures.keys() | {None} and row["qualification"],
                "invalid harvested material reference")
        repository_file(root, row["source_ref"], "original material owner")
        materials.add(row["id"])
    balancing = ecology_file(root, "balancing")
    scenarios = balancing["encounters"]
    require(balancing["schema_version"] == 1 and len({r["case"] for r in scenarios}) == len(scenarios) == 12,
            "ecology balancing coverage changed")
    for scenario in scenarios:
        require(assess_encounter(supported_presence=scenario["presence"], observed_behavior=scenario["behavior"],
                                 eligible=scenario["eligible"], actual_scene=True) == scenario["expected"],
                "ecology balancing fixture disagrees with outcome gate")
