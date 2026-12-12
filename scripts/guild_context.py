"""VLGS read-only owner projections. Never publish raw membership or contract records."""
import json
import re

if __package__:
    from .factions import faction_file
    from .validate import read_json, require
else:
    from factions import faction_file
    from validate import read_json, require

WAYFARERS = "wayfarers-guild"
CONCORD = "continental-guild-concord"
KINDS = set("membership persona rank qualification credential branch service fee offer accepted company "
            "leadership reputation eligibility discipline agreement history map".split())


def load(root, name):
    return read_json(root / "state/guilds" / (name + ".json"))


def payload(root, owner):
    text = (root / "entities" / (owner + ".md")).read_text()
    match = re.search(r"```json\n(.*?)\n```", text, re.S)
    require(match, f"missing structured Guild source {owner}")
    return json.loads(match[1])


def directory(root, *, review=False):
    """Encyclopedia navigation only. Exclude member, staff and secret fields."""
    network = payload(root, "mechanics/guild-network")
    profile = payload(root, "factions/wayfarers-guild")["profile"]
    guilds = {r["id"]: r["operating_status"] for r in faction_file(root, "references")["organizations"]
              if r["category"] == "guild"}
    result = {"operating": sorted(i for i, status in guilds.items() if status == "active"),
              "branches": [{k: branch[k] for k in ("id", "role", "settlement_id", "services")}
                           for branch in profile["branches"] if branch["classification"] == "CONFIRMED CANON"],
              "registered_commission_percent": profile["commission_policy"]["reference_percent"],
              "categories": load(root, "schema")["vocabulary"]}
    if review:
        rules = payload(root, "rules/guild-membership-and-contracts")["approved_professional_rules"]
        result["designs"] = network["approved_design_index"]["professional_guild_ids"]
        result["charter"] = CONCORD
        result["branch_candidates"] = [b["candidate_settlement_id"] for b in network["branch_candidates"]]
        result["annual_references_cp"] = {r["membership"]: r["amount_cp"] for r in rules["annual_dues_references"]}
    return result


def history(root):
    """Private lookup by original ID. Preserve null acceptance, payment and completion fields."""
    routes = payload(root, "mechanics/contract-registry")["contracts"]
    contracts = payload(root, "factions/wayfarers-guild")["contracts"]
    by_id = {r["contract_id"]: r for r in contracts}
    history_rows = {}
    for route in routes:
        cid, owner = route["contract_id"], route["owner_entity_id"]
        row = by_id[cid] if owner == WAYFARERS else payload(root, "quests/" + owner)
        require(cid == row["contract_id"] and cid not in history_rows, "ambiguous contract owner")
        history_rows[cid] = {"owner": owner, **{k: row.get(k) for k in (
            "classification", "objective", "difficulty", "acceptance_status", "completion_status",
            "payment_status", "historical_payment_cp", "status", "gross_cp", "expenses_cp", "net_cp")}}
    # The wandering arc has prose routes outside the older structured list.
    directory_text = (root / "entities/mechanics/contract-registry.md").read_text()
    arc = directory_text.split("## Year 861 contract routes")[1].split("## ")[0]
    for owner in re.findall(r"/entities/quests/([a-z0-9-]+)\.md", arc):
        cid = owner.upper() if owner.startswith("wg-") else owner
        require((root / f"entities/quests/{owner}.md").is_file() and cid not in history_rows,
                "invalid wandering contract route")
        history_rows[cid] = {"owner": owner}
    chronicle = "changes/chronicles/year861-days079-102-wandering-bard.md"
    require("WG-LH-861-079-001" in (root / chronicle).read_text(), "missing sluice evidence")
    history_rows["WG-LH-861-079-001"] = {"owner": chronicle}
    return history_rows


def atlas_link(root, branch_id):
    """Return settlement metadata only, without creating a building, pin or discovery."""
    sites = payload(root, "factions/dragon-slayer-academy")["profile"]["branches"]
    for branch in directory(root)["branches"] + [b for b in sites if b["classification"] == "CONFIRMED CANON"]:
        place = branch["settlement_id"]
        if branch["id"] != branch_id or not place:
            continue
        feature = read_json(root / "maps/catalog.json")["features"].get(place)
        if not feature:
            return None
        props = feature["properties"]
        if props["visibility"] != "player" or props["entityRef"] != f"entities/locations/{place}.md":
            return None
        return {"settlement": place, "placement": props["placementStatus"], "discovery": props["discoveryStatus"]}
    return None


def context(root, persona, *, kind=None, subject=None, grants=(), disclosures=()):
    """Trusted callers supply exact grants, never a blanket viewer privilege."""
    if not subject or not persona or kind not in KINDS:
        return []
    if kind == "rank" and subject == "adventurer-scale":
        return [{"kind": kind, "subject": subject, "ranks": load(root, "schema")["vocabulary"]["ranks"]}]
    if kind == "map":
        if (persona, kind, subject, "settlement") in grants:
            link = atlas_link(root, subject)
            return [link] if link else []
        return []
    output = []
    for row in [*load(root, "references"), *disclosures]:
        if set(row) != {"persona", "kind", "subject", "owner", "summary"}:
            continue
        if (row["kind"], row["subject"]) != (kind, subject) or row["persona"] not in (None, persona):
            continue
        summary = row["summary"]
        if isinstance(summary, str) and summary and (persona, kind, subject, summary) in grants:
            output.append({"subject": subject, "kind": kind, "summary": summary})
    return output


def validate_living_guilds(root):
    owners = {r["id"] for r in read_json(root / "index.json")["entries"]}
    view = directory(root, review=True)
    require(view["operating"] == [WAYFARERS] and len(set(view["designs"])) == 6,
            "review changes to Guild operations")
    proposed = {r["id"] for r in faction_file(root, "references")["organizations"]
                if r["category"] == "guild" and r["operating_status"] == "proposed"}
    require(proposed == set(view["designs"]) | {CONCORD} and proposed <= owners,
            "design and operating classifications disagree")
    require(view["registered_commission_percent"] == 10 and
            view["categories"]["ranks"] == "F E D C B A S S+".split(), "Guild policy drift")
    if (root / "maps/catalog.json").is_file():
        require(atlas_link(root, "wayfarers-guild:caelthorne-hq"), "missing public settlement reference")
    seen = set()
    for row in load(root, "references"):
        key = row["kind"], row["subject"], row["persona"]
        require(set(row) == {"kind", "subject", "owner", "summary", "persona"} and row["kind"] in KINDS
                and row["owner"] in owners and key not in seen and row["summary"] and row["subject"]
                and row["persona"] in {None, "duskiel", "venom", "theron-ashvale", "blackscale"},
                "invalid Guild projection")
        seen.add(key)
    schema = load(root, "schema")
    require(set(schema["fields"]) == set("guild membership credential promotion certification branch fee company "
            "discipline registration qualification license assessment recognition service contract recruitment "
            "reputation appeal animal agreement reinstatement".split()), "incomplete Guild schema")
    for vocabulary in schema["vocabulary"].values():
        require(vocabulary and len(vocabulary) == len(set(vocabulary)), "invalid Guild vocabulary")
    for fields in schema["fields"].values():
        require(len(fields) == len(set(fields)) and {"source_refs", "visibility"} <= set(fields),
                "invalid Guild record fields")
    rows = history(root)
    for n in range(1, 12):
        row = rows[f"WG-853-W{n:02}"]
        require(row["completion_status"] == "session-completed" and row["payment_status"] == "session-paid",
                "Westbridge settlement missing")
