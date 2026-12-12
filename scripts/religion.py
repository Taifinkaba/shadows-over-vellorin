"""Route religious evidence and verify independently supported future-play activities."""
from dataclasses import dataclass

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

DIRECTORY = "state/religion"


def religion_file(root, name):
    return read_json(root / DIRECTORY / f"{name}.json")


@dataclass(frozen=True)
class Practice:
    """An individual's independently evidenced dimensions, supplied by a trusted caller."""
    affiliation: bool | None = None
    belief: bool | None = None
    devotion: bool | None = None
    knowledge: bool | None = None
    standing: bool | None = None
    qualification: bool | None = None


def service_available(practice, *, willing, jurisdiction, resources, institution_available):
    return all(value is True for value in (practice.standing, willing, jurisdiction,
                                           resources, institution_available))


@dataclass(frozen=True)
class AbilityProof:
    actor: str
    persona: str
    ability: str
    source: str
    scope: str
    certified: bool
    demonstrated: bool


def divine_ability_available(proof, *, actor, persona, ability, scope, verified_authorities,
                            accessible, costs_supported, limitations_met):
    return (proof is not None and (actor, persona, ability, scope) ==
            (proof.actor, proof.persona, proof.ability, proof.scope)
            and proof.source in verified_authorities
            and all(v is True for v in (proof.certified, proof.demonstrated, accessible,
                                        costs_supported, limitations_met)))


EVENT_TYPES = {
    "practice": "religious-activity", "ritual": "religious-activity",
    "affiliation": "religious-activity", "ordination": "religious-activity",
    "blessing": "religious-activity", "institution": "religious-activity",
    "pilgrimage": "travel-encounter", "donation": "financial-transaction",
    "service": "religious-activity", "discovery": "discovery",
}


@dataclass(frozen=True)
class Activity:
    event_id: str
    claim_id: str
    kind: str
    actor: str
    persona: str
    subject: str
    owner_path: str
    evidence: tuple[str, ...]
    sequence: int
    timestamp: tuple


def stage_activity(receipt, *, authorized_play, resolved, willing, permissions, verified_sources,
                   previous=(), prerequisites_met=None, actual_effect=None):
    require(receipt.kind in EVENT_TYPES and all(x is True for x in (authorized_play, resolved, willing, permissions))
            and receipt.evidence and set(receipt.evidence) <= set(verified_sources),
            "religious activity requires resolved, consensual and sourced play")
    require(receipt.event_id and receipt.claim_id and receipt.actor and receipt.persona and receipt.subject
            and receipt.owner_path and type(receipt.sequence) is int and receipt.sequence > 0
            and len(receipt.timestamp) == 3
            and tick(dict(zip(("year", "day", "time"), receipt.timestamp))) is not None,
            "invalid religious activity identity or timestamp")
    require(all(row.event_id != receipt.event_id and row.claim_id != receipt.claim_id
                and row.sequence < receipt.sequence for row in previous), "duplicate or out-of-order religious activity")
    if receipt.kind in {"ritual", "ordination", "blessing", "service", "institution", "pilgrimage"}:
        require(prerequisites_met is True, "religious activity prerequisites remain unverified")
    if receipt.kind == "blessing":
        require(actual_effect in {"symbolic", "observed"}, "blessing needs documented ceremonial or observed scope")
    return receipt


def reconcile_activity(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    matches = [event for event in registry["events"][len(previous["events"]):] if event["event_id"] == receipt.event_id]
    require(len(matches) == 1, "religious activity requires one new shared event")
    event = matches[0]
    changes = (*event["state_changes"], *event["resource_changes"])
    require(event["event_type"] == EVENT_TYPES[receipt.kind] and event["confirmation_status"] == "confirmed"
            and event["visibility"] == "gm-restricted" and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year","campaign_day","campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and event["public_persona_id"] == receipt.persona
            and receipt.subject in event["affected_entity_ids"]
            and set(receipt.evidence) <= set(event["source_refs"])
            and any(c["claim_id"] == receipt.claim_id and c["owner_path"] == receipt.owner_path for c in changes),
            "event disagrees with religious activity or original owner")
    if receipt.kind == "donation":
        require(event["financial_transaction_refs"] and any(c["domain"] == "finance" for c in changes),
                "religious donation requires its actual VLEcS transaction")
    return receipt


def religion_context(root, persona, *, subject=None, category=None, viewer="public", grants=(), review=False):
    result = {"actor": persona, "references": [], "sites": [], "proposals": []}
    if not (subject or category):
        return result
    gm = viewer == "gm"
    granted = {ref for who, ref in grants if who == persona and viewer in {"player", "professional"}}
    data = religion_file(root, "references")
    for row in data["routes"]:
        if ((not subject or subject in (row["id"], row["owner_id"]))
                and (not category or category == row["category"])
                and (gm or row["visibility"] == "public" or row["id"] in granted)):
            fields = row if gm else {k:row[k] for k in ("id","category","scope")}
            result["references"].append(fields)
    if gm and subject:
        result["sites"] = [r for r in data["sites"] if r["owner_id"] == subject]
        if review:
            result["proposals"] = [r for r in religion_file(root, "proposals")["traditions"] if r["id"] == subject]
    result["references"] = result["references"][:12]
    return result


def validate_religion(root):
    import re
    from jsonschema import Draft202012Validator

    if __package__:
        from .ecology import lineage_rows
    else:
        from ecology import lineage_rows

    data = religion_file(root, "references")
    Draft202012Validator(religion_file(root, "schema")).validate(data)
    index = {r["id"]:r for r in read_json(root / "index.json")["entries"]}
    paths = {r["path"] for r in index.values() if r["visibility"] == "gm-secret"}
    checked = set()
    for row in data["routes"]:
        owner = index.get(row["owner_id"], {})
        require(row["id"] not in checked and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",row["id"])
                and owner.get("path") == row["source_ref"] and row["source_ref"] not in paths
                and (row["visibility"] != "public" or owner["visibility"] == "public"),
                "invalid religion route, owner or visibility")
        repository_file(root,row["source_ref"],"religion owner")
        checked.add(row["id"])
    myths = read_json(root / "state/mythology/references.json")
    sites = {r["owner_id"]:r for r in myths["sites"]}
    require(len(data["sites"]) == len({r["owner_id"] for r in data["sites"]}), "duplicate religious site reference")
    for row in data["sites"]:
        require(row["owner_id"] in sites and row["source_ref"] == sites[row["owner_id"]]["source_ref"]
                and row["source_ref"] not in paths and row["visibility"] == "gm-reference",
                "religious site must reuse a disclosed site authority")
    lineage_source = "entities/mechanics/species-and-lineage-registry.md"
    lineages = {row["id"] for row in lineage_rows(root, lineage_source)}
    for row in data["lineage_reviews"]:
        require(row["source_ref"] == lineage_source and row["lineage_id"] in lineages,
                "divine-affinity review must reuse an existing lineage")
    for source in data["integrations"].values():
        require(source not in paths, "religion integration points to a restricted source")
        repository_file(root, source, "religion integration")
    proposal = religion_file(root, "proposals")
    require(proposal["schema_version"] == 1 and proposal["source"] and len(proposal["traditions"]) == 5,
            "religion proposal coverage changed")
    for row in proposal["traditions"]:
        require(set(row) == {"id","name","domains","beliefs","services","review","status"}
                and row["status"] == "prospective" and row["id"] not in checked | index.keys()
                and all(row[k] for k in ("domains","beliefs","services","review")), "unsupported religion adoption")
        checked.add(row["id"])
    review = religion_file(root, "review")
    require(review["schema_version"] == 1 and len({r["case"] for r in review["comparisons"]}) == 12,
            "religion comparison coverage changed")
    for row in review["comparisons"]:
        profile = Practice(row["participation"], row["belief"], row["devotion"], row["knowledge"], row["standing"])
        require(service_available(profile, willing=True, jurisdiction=True, resources=row["resources"],
                                  institution_available=True) == row["expected_service"]
                and divine_ability_available(None, actor="example", persona="example", ability="example",
                    scope="example", verified_authorities=(), accessible=True, costs_supported=True,
                    limitations_met=True) == row["expected_divine_use"], "religion comparison disagrees with gates")
