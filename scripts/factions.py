"""Evidence-scoped faction authority, agreements, and VLAS operation reconciliation."""
from dataclasses import dataclass

if __package__:
    from .agency import tick, transition
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, repository_file, require
else:
    from agency import tick, transition
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, repository_file, require

DIRECTORY = "state/factions"
STATUSES = {"proposed", "forming", "active", "temporarily-inactive", "dormant", "disrupted",
            "fragmented", "merged", "dissolved", "destroyed", "historical", "unresolved"}


def faction_file(root, name):
    return read_json(root / DIRECTORY / f"{name}.json")


@dataclass(frozen=True)
class Delegation:
    faction: str
    actor: str
    action: str
    jurisdiction: str
    source: str


def permits_action(grant, *, faction, actor, action, jurisdiction, verified_sources, available):
    return (available is True and grant is not None
            and (grant.faction, grant.actor, grant.action, grant.jurisdiction) ==
            (faction, actor, action, jurisdiction) and grant.source in verified_sources)


@dataclass(frozen=True)
class Agreement:
    parties: frozenset[str]
    scope: str
    obligations: frozenset[str]
    source: str
    starts: int | None
    ends: int | None


def treaty_applies(agreement, *, party, counterparty, scope, obligation, minute, verified_sources):
    """Match an actual ratified agreement to its parties, exact obligation, and term."""
    return (agreement is not None and party != counterparty and {party, counterparty} <= agreement.parties
            and scope == agreement.scope and obligation in agreement.obligations
            and agreement.source in verified_sources and type(minute) is int
            and type(agreement.starts) is int and minute >= agreement.starts
            and (agreement.ends is None or (type(agreement.ends) is int and minute <= agreement.ends)))


def verify_operation(before, after, *, delegation, faction, jurisdiction, action, verified_sources,
                     authorized_play, available, elapsed_until, worked_minutes=None,
                     satisfied=(), verified_events=(), used_events=(), capacity=None, concurrent=()):
    """Use the original agency clock and concurrent resource accounting."""
    require(delegation is not None and delegation.actor in after["actor_ids"]
            and permits_action(delegation, faction=faction, actor=delegation.actor, action=action,
                               jurisdiction=jurisdiction, verified_sources=verified_sources, available=available),
            "operation needs evidenced decision authority and actual personnel availability")
    transition(before, after, authorized_play=authorized_play, elapsed_until=elapsed_until,
               worked_minutes=worked_minutes, satisfied=satisfied, verified_events=verified_events,
               used_events=used_events, capacity=capacity, concurrent=concurrent)


@dataclass(frozen=True)
class FactionReceipt:
    event_id: str
    claim_id: str
    faction: str
    actor: str
    persona: str | None
    owner_path: str
    kind: str
    evidence: tuple[str, ...]
    sequence: int
    timestamp: tuple


EVENT_TYPES = {
    "leadership": "faction-operation", "membership": "faction-operation",
    "agreement": "faction-operation", "operation": "faction-operation",
    "restructure": "faction-operation", "reputation": "faction-operation",
    "transfer": "inventory-transfer", "payment": "financial-transaction",
}


def stage_receipt(receipt, *, delegation, jurisdiction, authorized_play, resolved, available,
                  verified_sources, previous=(), required_consent=None):
    require(authorized_play is True and resolved is True and receipt.kind in EVENT_TYPES
            and permits_action(delegation, faction=receipt.faction, actor=receipt.actor, action=receipt.kind,
                               jurisdiction=jurisdiction, verified_sources=verified_sources, available=available),
            "faction receipt requires resolved and authorized activity")
    require(receipt.event_id and receipt.claim_id and receipt.owner_path and receipt.evidence
            and set(receipt.evidence) <= set(verified_sources)
            and len(receipt.timestamp) == 3 and type(receipt.sequence) is int and receipt.sequence > 0
            and tick(dict(zip(("year","day","time"),receipt.timestamp))) is not None,
            "invalid faction receipt identity or source")
    if receipt.kind in {"membership","agreement","transfer","payment","restructure"}:
        require(required_consent is True, "relevant participants or owners must authorize faction activity")
    require(all(r.event_id != receipt.event_id and r.claim_id != receipt.claim_id and r.sequence < receipt.sequence
                for r in previous), "duplicate or out-of-order faction receipt")
    return receipt


def reconcile_faction(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    matches = [e for e in registry["events"][len(previous["events"]):] if e["event_id"] == receipt.event_id]
    require(len(matches) == 1, "faction receipt needs one new shared event")
    event = matches[0]
    changes = (*event["state_changes"], *event["resource_changes"])
    require(event["visibility"] == "gm-restricted" and event["confirmation_status"] == "confirmed"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["event_type"] == EVENT_TYPES[receipt.kind]
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year","campaign_day","campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and event["public_persona_id"] == receipt.persona
            and receipt.faction in event["faction_refs"]
            and set(receipt.evidence) <= set(event["source_refs"])
            and any(c["claim_id"] == receipt.claim_id and c["owner_path"] == receipt.owner_path for c in changes),
            "shared event disagrees with faction receipt or owner")
    if receipt.kind in {"transfer","payment"}:
        reference, domain = ("inventory_transaction_refs","inventory") if receipt.kind == "transfer" else (
            "financial_transaction_refs","finance")
        require(event[reference] and any(c["domain"] == domain for c in changes),
                "faction asset activity requires the original financial or inventory transaction")
    return receipt


def faction_context(root, persona, *, subject=None, category=None, viewer="public", grants=(), review=False):
    result = {"actor": persona, "organizations": [], "authorities": [], "localities": []}
    if not (subject or category):
        return result
    gm = viewer == "gm"
    allowed = {ref for who, ref in grants if who == persona and viewer in {"player","professional"}}
    data = faction_file(root,"references")
    for row in data["organizations"]:
        if ((not subject or subject == row["id"]) and (not category or category == row["category"])
                and (row["operating_status"] != "proposed" or gm and review)
                and (gm or row["visibility"] == "public" or row["id"] in allowed)):
            result["organizations"].append(row if gm else {k:row[k] for k in ("id","category","operating_status")})
    if subject:
        result["authorities"] = [r if gm else {k:r[k] for k in ("id","scope")}
                                 for r in data["authorities"] if subject in (r["id"],r["owner_id"])
                                 and (gm or r["id"] in allowed or r["visibility"] == "public")]
        if gm:
            result["localities"] = [r for r in data["localities"] if subject in (r["id"],r["owner_id"])]
    result["organizations"] = result["organizations"][:12]
    return result


def validate_factions(root):
    import re
    from jsonschema import Draft202012Validator

    data = faction_file(root,"references")
    Draft202012Validator(faction_file(root,"schema")).validate(data)
    index = {r["id"]:r for r in read_json(root / "index.json")["entries"]}
    faction_ids = {i for i,r in index.items() if r["type"] == "factions" and r["visibility"] != "gm-secret"}
    private_paths = {r["path"] for r in index.values() if r["visibility"] == "gm-secret"}
    registered = set()
    for row in data["organizations"]:
        identifier = row["id"]
        require(identifier in faction_ids - registered and index[identifier]["path"] == row["source_ref"]
                and index[identifier]["status"] == row["source_status"] and row["operating_status"] in STATUSES
                and (row["visibility"] != "public" or index[identifier]["visibility"] == "public"),
                "invalid faction owner, source status or disclosure")
        source = repository_file(root,row["source_ref"],"faction owner").read_text()
        if ("Approved independent professional-guild design" in source or "Safe public criminal-faction design" in source
                or identifier == "continental-guild-concord"):
            require(row["operating_status"] == "proposed", "design cannot activate an organization")
        registered.add(identifier)
    require(registered == faction_ids, "faction directory audit is incomplete")
    for row in (*data["authorities"],*data["localities"]):
        owner = index.get(row["owner_id"], {})
        require(row["id"] not in registered and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",row["id"])
                and owner.get("path") == row["source_ref"] and row["source_ref"] not in private_paths
                and (row["visibility"] != "public" or owner["visibility"] == "public"),
                "invalid faction authority or private publication")
        repository_file(root,row["source_ref"],"faction authority")
        registered.add(row["id"])
    for path in data["integrations"].values():
        require(path not in private_paths, "private faction integration")
        repository_file(root,path,"faction subsystem owner")
    review = faction_file(root,"review")
    require(review["schema_version"] == 1 and len({r["case"] for r in review["comparisons"]}) == 12,
            "incomplete faction comparisons")
    for row in review["comparisons"]:
        grant = Delegation("fixture","delegate","operate","local","evidence") if row["authority"] else None
        require(permits_action(grant,faction="fixture",actor="delegate",action="operate",
                               jurisdiction="local" if row["matches"] else "other",
                               verified_sources={"evidence"},available=row["available"]) == row["expected"],
                "faction comparison disagrees with scoped delegation")
