"""Evidence-scoped equipment and tournament views for the inventory system."""
from hashlib import sha256
import json
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .validate import read_json, repository_file, require
else:
    from validate import read_json, repository_file, require

REGISTRY = "state/inventory/equipment.json"
SCHEMA = "state/inventory/equipment.schema.json"
PERSONAS = {"theron", "duskiel", "venom"}
APPROVED = {"approved", "approved-with-restrictions"}
UNKNOWN = (
    "version", "legal_owner", "custodian", "location", "quantity", "historical_quantity",
    "slot", "wearing_status", "weight_lb", "condition", "defense_bonus", "resistance",
    "damage", "pool", "construction", "certification", "operational_status",
)


def load_equipment(root):
    path = Path(root) / REGISTRY
    return read_json(path) if path.is_file() else None


def configuration_key(item, host=None):
    """An approval applies to the inspected base revision and installed modifications."""
    installed = sorted((mod["id"], mod["revision"]) for mod in item.get("modifications", ())
                       if mod["status"] == "installed")
    configuration = [item["id"], item.get("version"), item.get("revision", 0), installed]
    if host is not None:
        configuration.append(configuration_key(host))
    return sha256(json.dumps(configuration, separators=(",", ":")).encode()).hexdigest()


def tournament_status(entry, item, host=None):
    status = entry["authorization"]
    if status in APPROVED and entry["inspected_configuration"] != configuration_key(item, host):
        return "requires-reinspection"
    return status


def eligible_function(item, function_id, persona, *, available):
    """Return established terms for an explicitly available item without activating it."""
    physical_id = item.get("parent") or item["id"]
    if (item["assigned_identity"] != persona or physical_id not in available
            or item["kind"] not in {"item", "access", "effect", "component"}):
        return None
    return next((f for f in item.get("functions", ()) if f["id"] == function_id
                 and f["status"] == "certified"), None)


def derive_defense(natural, items, persona, worn, *, complete, reviewed_kit=None):
    """Use the caller's verified worn set. An observed kit total is an alternative input."""
    require(type(natural) is int and natural >= 0, "invalid natural defense")
    roles = set()
    worn = list(worn)
    require(len(set(worn)) == len(worn), "duplicate worn item")
    for ident in worn:
        item = items.get(ident)
        require(item is not None and item["assigned_identity"] == persona
                and item["kind"] == "item" and item.get("wearing_status") != "stored",
                "item is unavailable to the worn configuration")
        slot = item.get("slot")
        require(slot is not None and slot not in roles, "unknown or conflicting worn slot")
        roles.add(slot)
        require(not set(item.get("defense_overlaps", ())).intersection(worn),
                "overlapping armor contributions")
    if reviewed_kit is not None:
        require(not worn and reviewed_kit["persona"] == persona and reviewed_kit["natural"] == natural
                and reviewed_kit["equipped"] >= natural,
                "a reviewed kit total must stand alone in the matching persona and natural DEF")
        return reviewed_kit["equipped"]
    if not complete:
        return None
    bonuses = [items[ident].get("defense_bonus") for ident in worn]
    return natural + sum(bonuses) if all(value is not None for value in bonuses) else None


def _target(item, entry):
    if entry["target"] == "item":
        require(entry["component"] is None, "an item declaration cannot name a component")
        return item
    collection = "functions" if entry["target"] == "function" else "modifications"
    target = next((row for row in item.get(collection, ()) if row["id"] == entry["component"]), None)
    require(target is not None, "unknown declared component")
    return target


def _validate_approval(entry, item, target, host):
    if entry["authorization"] not in APPROVED:
        return
    require(entry["inspection"] == "completed" and entry["authority"] and entry["category"]
            and entry["inspected_configuration"],
            "approval requires scoped inspection and authority")
    if tournament_status(entry, item, host) == "requires-reinspection":
        return
    body = host if item["kind"] == "effect" else item
    require(body is not None and body["kind"] in {"item", "component"}
            and body.get("construction") == "mechanically-completed"
            and body.get("certification") in {"mechanical", "full", "partial"}
            and body.get("operational_status") not in {"damaged", "under-repair", "retired", "lost-or-destroyed"},
            "the inspected item must have established usable construction")
    require(item["kind"] != "effect" or entry["target"] == "function",
            "a hosted enchantment requires individual function approval")
    if entry["target"] == "function":
        require(target["status"] == "certified", "uncertified function cannot be approved")
    elif entry["target"] == "modification":
        require(target["status"] == "installed" and target["certification"] == "certified",
                "only an installed certified modification can be approved")
    require(entry["authorization"] != "approved-with-restrictions" or entry["restrictions"],
            "restricted approval requires recorded restrictions")


def validate_equipment(root, index):
    data = load_equipment(root)
    if data is None:
        return
    schema = read_json(root / SCHEMA)
    Draft202012Validator.check_schema(schema)
    failure = next(Draft202012Validator(schema).iter_errors(data), None)
    require(failure is None, f"equipment schema: {failure.message}" if failure else "")
    rows = data["equipment"]
    items = {item["id"]: item for item in rows}
    require(len(items) == len(rows), "duplicate equipment identifier")
    names = set()

    def evidence(records):
        for record in records:
            path = repository_file(root, record["source_ref"], "equipment evidence")
            require(record["quote"] is None or record["quote"] in path.read_text(),
                    "equipment evidence quote missing")

    active_slots = set()
    for item in rows:
        owner = index.get(item["authority_id"])
        require(owner is not None and owner["visibility"] != "gm-secret", "unknown equipment authority")
        require(any(record["source_ref"] == owner["path"] for record in item["evidence"]),
                "equipment evidence must include its owner")
        evidence(item["evidence"])
        for name in (item["name"], *item.get("aliases", ())):
            key = " ".join(name.casefold().split())
            require(key not in names, "duplicate equipment name or alias")
            names.add(key)
        for field in ("functions", "modifications"):
            keys = [row["id"] for row in item.get(field, ())]
            require(len(set(keys)) == len(keys), "duplicate equipment component")
        require(set(item.get("defense_overlaps", ())).issubset(items.keys() - {item["id"]}),
                "unknown overlapping equipment")
        require(item.get("parent") is None or (item["parent"] in items and item["parent"] != item["id"]
                and items[item["parent"]]["kind"] == "item"
                and items[item["parent"]]["assigned_identity"] == item["assigned_identity"]),
                "invalid equipment component owner")
        if item["kind"] == "component":
            require(item.get("parent") and item.get("legal_owner") is None and item.get("quantity") is None,
                    "a component shares the parent equipment ownership")
        if item["kind"] != "item":
            require(item.get("wearing_status") != "worn" and item.get("defense_bonus") is None
                    and item.get("pool") is None, "non-item record cannot provide worn defense or an independent pool")
        if item.get("wearing_status") == "worn":
            key = (item["assigned_identity"], item.get("slot"))
            require(all(key) and item.get("wearing_as_of") and key not in active_slots,
                    "conflicting equipped slot or missing wear evidence")
            active_slots.add(key)
        pool = item.get("pool")
        if pool:
            require(pool["current"] is None or pool["current"] <= pool["capacity"],
                    "independent current reading exceeds capacity")
            require(pool["current"] is None or pool.get("reading_as_of"), "missing resource reading timestamp")
        condition = item.get("condition")
        if condition:
            require(condition["integrity"] <= condition["maximum"], "condition exceeds maximum")
    seen = set()
    for entry in data["declarations"]:
        item = items.get(entry["equipment_id"])
        require(item is not None and (item["assigned_identity"] == entry["competitor"]
                or (item["assigned_identity"] is None and entry["evidence_status"] == "staged"
                    and entry["visibility"] == "competitor" and entry["authorization"] not in APPROVED)),
                "declaration outside the competitor's equipment scope")
        require(entry["visibility"] != "public" or (item["visibility"] == "identity"
                and entry["competitor"] != "theron" and entry["evidence_status"] == "adopted"),
                "restricted equipment in a public declaration")
        key = tuple(entry[k] for k in ("tournament", "competitor", "category", "equipment_id", "target", "component"))
        require(key not in seen, "duplicate tournament declaration")
        seen.add(key)
        evidence(entry["evidence"])
        target = _target(item, entry)
        require(entry["evidence_status"] != "staged" or entry["authorization"] not in APPROVED,
                "staged evidence cannot approve equipment")
        _validate_approval(entry, item, target, items.get(item.get("parent")))
    for packet in data["staged_sessions"]:
        evidence(packet["evidence"])
        bracer = packet["bracer"]
        require(bracer["equipment_id"] in items
                and items[bracer["equipment_id"]]["assigned_identity"] == packet["persona"]
                and bracer["housing_quote_cp"] == bracer["reported_deposit_cp"] + bracer["outstanding_cp"]
                and packet["hp"] <= packet["hp_max"] and packet["mp"] <= packet["mp_max"],
                "invalid staged equipment report")
    worn_counts = {}
    for item in items.values():
        if item.get("wearing_status") == "worn":
            key = (item["assigned_identity"], item["wearing_as_of"])
            worn_counts.setdefault(key, []).append(item["id"])
    for row in data["historical_defense"]:
        evidence(row["evidence"])
        require(row["natural"] <= row["equipped"], "inconsistent historical DEF")
    for persona, snapshot in data["complete_worn_snapshots"].items():
        evidence(snapshot["evidence"])
        require(set(snapshot["worn_ids"]) == set(worn_counts.get((persona, snapshot["as_of"]), ())),
                "complete worn snapshot and verified equipment differ")



def _declarations(data, items, persona, *, public=False, tournament=None):
    def status(entry):
        item = items[entry["equipment_id"]]
        return tournament_status(entry, item, items.get(item.get("parent")))

    return [
        {key: entry[key] for key in ("tournament", "category", "equipment_id", "target", "component",
                                    "inspection", "restrictions", "evidence_status")}
        | {"authorization": status(entry)}
        | ({} if public else {key: entry[key] for key in ("authority", "inspected_configuration", "evidence")})
        for entry in data["declarations"] if entry["competitor"] == persona
        and (tournament is None or entry["tournament"] == tournament)
        and (not public or (entry["visibility"] == "public"
             and items[entry["equipment_id"]]["visibility"] == "identity"
             and items[entry["equipment_id"]]["assigned_identity"] == persona
             and entry["evidence_status"] == "adopted" and persona != "theron"))
    ]


def public_declarations(root, competitor, tournament):
    """Only reviewed public disclosures for the exact competitor and event."""
    data = load_equipment(root)
    if data is None or not tournament or competitor not in PERSONAS:
        return []
    return _declarations(data, {i["id"]: i for i in data["equipment"]}, competitor,
                         public=True, tournament=tournament)


def equipment_context(root, persona, *, observer=None, expanded=False, checkpoint=None):
    """Project equipment for a previously authenticated player or trusted GM request."""
    if observer not in {"player", "gm"} or persona not in PERSONAS:
        return {}
    data = load_equipment(root)
    if data is None:
        return {}
    items = {i["id"]: i for i in data["equipment"]}
    scoped = [i for i in items.values() if i["assigned_identity"] == persona
              and (i["visibility"] != "gm-only" or observer == "gm")]
    date = time = None
    defense = {"natural": None, "reported_equipped": None, "derived_equipped": None}
    if checkpoint is not None and (
        checkpoint.get("provenance", {}).get("wandering_bard", {}).get("active_persona", "").casefold()
        == persona
    ):
        date, time = checkpoint["date"], checkpoint["time"]
        defense.update(natural=checkpoint["theron"]["defense"],
                       reported_equipped=checkpoint["resources"]["equipped_defense"],
                       physical_resistance=checkpoint["provenance"]["wandering_bard"].get("innate_physical_resistance_percent"),
                       direct_magic_resistance=checkpoint["provenance"]["wandering_bard"].get("tested_direct_magic_resistance_percent"))
    worn = [
        i["id"] for i in scoped if date is not None and time is not None
        and i.get("wearing_status") == "worn" and i.get("wearing_as_of") == f"{date} {time}"
    ]
    snapshot = data["complete_worn_snapshots"].get(persona, {})
    if defense["natural"] is not None and snapshot.get("as_of") == f"{date} {time}" and set(worn) == set(snapshot["worn_ids"]):
        defense["derived_equipped"] = derive_defense(defense["natural"], items, persona, worn, complete=True)
    result = {
        "identity": persona, "worn": worn, "defense": defense,
        "last_recorded": [{"id": i["id"], "name": i["name"], "condition": i["condition"]}
                          for i in scoped if i.get("condition")],
        "known_slots": [{"id": i["id"], "name": i["name"], "slot": i["slot"]}
                        for i in scoped if i["id"] in worn],
        "inspection_pending": sum(entry["inspection"] == "pending" for entry in data["declarations"]
                                  if entry["competitor"] == persona and entry["evidence_status"] == "adopted"),
    }
    if observer == "gm":
        result["staged_declarations"] = sum(entry["competitor"] == persona and entry["evidence_status"] == "staged"
                                            for entry in data["declarations"])
    if expanded:
        visible_ids = {item["id"] for item in scoped}
        result["equipment"] = [{k: i.get(k) for k in UNKNOWN} | i for i in scoped]
        result["declarations"] = [entry for entry in _declarations(data, items, persona)
                                  if observer == "gm" or (entry["equipment_id"] in visible_ids
                                                         and entry["evidence_status"] == "adopted")]
        result["tournament_approved"] = [entry for entry in result["declarations"]
                                          if entry["authorization"] in APPROVED]
        result["historical_defense"] = [row for row in data["historical_defense"] if row["persona"] == persona]
    return result
