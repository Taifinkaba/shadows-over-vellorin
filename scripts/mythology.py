"""Evidence-scoped historical references and shared-event checks for future discoveries."""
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

DIRECTORY = "state/mythology"
STATUSES = {"unverified", "rumored", "single-source", "attested", "independent-accounts",
            "partially-corroborated", "strongly-supported", "confirmed", "contradicted",
            "disproven", "fabricated", "unresolved"}


def myth_file(root, name):
    return read_json(root / DIRECTORY / f"{name}.json")


@dataclass(frozen=True)
class Evidence:
    claim: str
    source: str
    origin: str
    kind: str
    direction: str


def assess_claim(claim, evidence):
    """Assess the exact assertion using attributed evidence with independent provenance."""
    rows = [row for row in evidence if row.claim == claim]
    require(all(row.source and row.origin and row.kind in {"rumor", "testimony", "record", "trace",
                "verified-observation", "verified-deception"} and row.direction in {"supports", "contradicts"}
                for row in rows), "claim evidence requires attributed provenance and direction")
    if not rows:
        return "unverified"
    supporting = [row for row in rows if row.direction == "supports"]
    opposing = [row for row in rows if row.direction == "contradicts"]
    decisive = {"verified-observation", "verified-deception"}
    if supporting and opposing:
        if all(row.kind in {"rumor", "testimony", "record"} for row in supporting) and any(
                row.kind in decisive for row in opposing):
            return "fabricated" if any(row.kind == "verified-deception" for row in opposing) else "disproven"
        return "unresolved"
    if opposing:
        if any(row.kind == "verified-deception" for row in opposing):
            return "fabricated"
        return "disproven" if any(row.kind == "verified-observation" for row in opposing) else "contradicted"
    if any(row.kind == "verified-observation" for row in supporting):
        return "confirmed"
    origins = {row.origin for row in supporting if row.kind != "rumor"}
    if any(row.kind == "trace" for row in supporting):
        return "partially-corroborated"
    if len(origins) > 1:
        return "independent-accounts"
    if any(row.kind == "record" for row in supporting):
        return "attested"
    return "single-source" if origins else "rumored"


@dataclass(frozen=True)
class Discovery:
    event_id: str
    claim_id: str
    affected_entity: str
    actor: str
    persona: str
    owner_path: str
    change_id: str
    evidence: tuple[str, ...]
    visibility: str
    timestamp: tuple
    sequence: int


def stage_discovery(receipt, *, authorized_play, observed, verified_sources, verified_claim,
                    known_claim, previous=()):
    require(authorized_play is True and observed is True and known_claim is True
            and receipt.claim_id == verified_claim and receipt.evidence
            and set(receipt.evidence) <= set(verified_sources), "discovery requires actual claim-scoped play evidence")
    require(receipt.event_id and receipt.claim_id and receipt.change_id and receipt.actor and receipt.persona
            and receipt.owner_path and receipt.affected_entity and receipt.visibility == "gm-restricted"
            and type(receipt.sequence) is int and receipt.sequence > 0 and len(receipt.timestamp) == 3
            and tick(dict(zip(("year", "day", "time"), receipt.timestamp))) is not None,
            "invalid discovery receipt")
    require(all(row.event_id != receipt.event_id and row.change_id != receipt.change_id and row.sequence < receipt.sequence
                and (row.actor, row.persona, row.claim_id) != (receipt.actor, receipt.persona, receipt.claim_id)
                for row in previous), "duplicate or out-of-order discovery")
    return receipt


def reconcile_discovery(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    matches = [event for event in registry["events"][len(previous["events"]):] if event["event_id"] == receipt.event_id]
    require(len(matches) == 1, "myth discovery requires one new shared event")
    event = matches[0]
    require(event["event_type"] == "discovery" and event["originating_system"] == "discovery"
            and event["confirmation_status"] == "confirmed" and event["visibility"] == receipt.visibility
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and event["public_persona_id"] == receipt.persona
            and receipt.affected_entity in event["affected_entity_ids"]
            and set(receipt.evidence) <= set(event["source_refs"])
            and any(change["owner_path"] == receipt.owner_path and change["claim_id"] == receipt.change_id
                    and change["domain"] == "discovery" for change in event["state_changes"]),
            "discovery receipt disagrees with the shared event or original owner")
    return receipt


def mythology_context(root, persona, *, subject=None, category=None, grants=(), viewer="public", review=False):
    """Return compact, claim-specific information already authorized for the viewer."""
    result = {"actor": persona, "myths": [], "designs": []}
    if not (subject or category):
        return result
    gm = viewer == "gm"
    if gm and review and subject:
        proposals = myth_file(root, "proposals")
        result["designs"] = [row for group in ("creatures", "locations", "folklore")
                             for row in proposals[group] if row["id"] == subject]
    data = myth_file(root, "references")
    authorized = {(who, claim) for who, claim in grants if viewer in {"player", "professional"} and who == persona}
    claims = {row["id"]: row for row in data["claims"]}
    for row in data["records"]:
        relevant = not subject or subject in {row["id"], *row["owner_ids"], *row["claim_ids"]}
        if not relevant or (category and category != row["category"]):
            continue
        public_fields = {"id", "statement", "verification"}
        visible = []
        for claim_id in row["claim_ids"]:
            item = claims[claim_id]
            if subject in claims and claim_id != subject:
                continue
            if item["visibility"] == "public" or gm or (persona, claim_id) in authorized:
                visible.append(item if gm else {key: item[key] for key in public_fields})
        if visible:
            entry = {key: row[key] for key in ("id", "title", "category")}
            if gm:
                entry["owner_ids"] = row["owner_ids"]
            result["myths"].append({**entry, "claims": visible})
    result["myths"] = result["myths"][:12]
    return result


def validate_mythology(root):
    from jsonschema import Draft202012Validator
    import re

    data = myth_file(root, "references")
    schema = myth_file(root, "schema")
    Draft202012Validator(schema).validate(data)
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    restricted = {row["path"] for row in index.values() if row["visibility"] == "gm-secret"}
    records = {r["id"]: r for r in data["records"]}
    claims = {c["id"]: c for c in data["claims"]}
    require(len(records) == len(data["records"]) and len(claims) == len(data["claims"]), "duplicate mythology ID")
    visited = set()
    for key, row in records.items():
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) and row["claim_ids"] and row["owner_ids"]
                and all(owner in index and index[owner]["path"] not in restricted for owner in row["owner_ids"]),
                "invalid mythology record or restricted owner reference")
        require(not visited.intersection(row["claim_ids"]), "duplicate mythology claim ownership")
        visited.update(row["claim_ids"])
        for identifier in row["claim_ids"]:
            claim = claims.get(identifier)
            require(claim is not None and claim["myth_id"] == key and identifier.startswith(key + ":")
                    and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier.partition(":")[2])
                    and claim["verification"] in STATUSES
                    and (claim["visibility"] != "public" or row["visibility"] == "public"),
                    "invalid claim owner, identifier or disclosure")
            source = set(claim["source_refs"])
            supports = set(claim["supporting_refs"])
            opposes = set(claim["contradictory_refs"])
            require(source and source <= {index[owner]["path"] for owner in row["owner_ids"]}
                    and not supports.intersection(opposes)
                    and (claim["verification"] not in {"confirmed", "attested", "strongly-supported",
                         "independent-accounts", "partially-corroborated", "single-source"} or supports)
                    and (claim["verification"] not in {"contradicted", "disproven", "fabricated"} or opposes),
                    "claim verification is missing appropriate evidence")
            for path in source | supports | opposes:
                require(path not in restricted, "restricted evidence cannot be committed in mythology")
                repository_file(root, path, "mythology evidence")
    require(visited == claims.keys(), "unowned mythology claim")
    sites = set()
    for site in data["sites"]:
        owner = index.get(site["owner_id"])
        require(owner and owner["type"] == "locations" and owner["path"] == site["source_ref"]
                and owner["path"] not in restricted and site["owner_id"] not in sites,
                "invalid or duplicated mythology site")
        sites.add(site["owner_id"])
    for path in data["integrations"].values():
        require(path not in restricted, "restricted mythology integration")
        repository_file(root, path, "mythology integration")
    proposals = myth_file(root, "proposals")
    require(proposals["schema_version"] == 1 and proposals["source"], "missing mythology proposal provenance")
    proposal_ids = set()
    for group, count, fields in (
        ("creatures", 6, {"id","name","rank","defense","hp","mp","site_ref","concept","hypothesis","status"}),
        ("locations", 6, {"id","name","region_hint","review_note","status"}),
        ("folklore", 4, {"id","name","concept","hypothesis","status"}),
    ):
        require(len(proposals[group]) == count, "incomplete mythology proposal review")
        for row in proposals[group]:
            require(set(row) == fields and row["status"] == "prospective"
                    and row["id"] not in (proposal_ids | index.keys() | records.keys()),
                    "proposal conflicts with an authoritative record")
            proposal_ids.add(row["id"])
            if group == "creatures":
                require(row["hp"] is row["mp"] is None and row["rank"] in {"B", "C", "D"}
                        and type(row["defense"]) is int and row["defense"] > 0
                        and row["site_ref"] in {site["id"] for site in proposals["locations"]},
                        "mythical designation cannot confer a confirmed creature or statistic")
    require(len(proposals["symbolism"]) == 9, "incomplete symbolism review")
    for row in proposals["symbolism"]:
        require(row["status"] == "interpretive-proposal" and
                (row["owner_id"] is None or (row["owner_id"] in index and index[row["owner_id"]]["path"] not in restricted)),
                "unsupported symbolism adoption")
    fixtures = myth_file(root, "review")
    require(fixtures["schema_version"] == 1 and len({r["case"] for r in fixtures["comparisons"]}) == 12,
            "incomplete mythology review comparisons")
    for item in fixtures["comparisons"]:
        require(assess_claim("synthetic", [Evidence("synthetic", *row) for row in item["evidence"]]) == item["expected"],
                "synthetic claim comparison does not match evidence rules")
