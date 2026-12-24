"""Validate a historical reference projection without replaying owner effects."""
if __package__:
    from .culinary_system import _identified, _sources
    from .validate import read_json, repository_file, require
else:
    from culinary_system import _identified, _sources
    from validate import read_json, repository_file, require

KINDS = {"historical-meal", "historical-order", "verified-consumption", "historical-ingredient-purchase",
         "historical-stock", "current-verified-stock", "historical-equipment-purchase", "historical-recipe",
         "verified-recipe-acquisition", "demonstrated-experience", "personal-preference", "planned-facility",
         "unresolved-historical-claim", "prospective-design", "historical-facility"}


def historical_records(root, data, index):
    records = _identified(data["references"], "culinary historical reference")
    archive_keys, linked = set(), set()
    restricted = {row["path"] for row in index.values() if row["visibility"] == "gm-secret"}
    events = None
    for row in records.values():
        source = row["source_path"]
        key = (source, row["evidence"])
        require(key not in archive_keys and row["kind"] in KINDS - {"current-verified-stock"}
                and source in row["source_refs"] and row["evidence"] in repository_file(root, source, "history").read_text(),
                "duplicated, current-stock, or unsupported historical culinary reference")
        archive_keys.add(key)
        _sources(root, row["source_refs"], restricted)
        require(all(ident in index and index[ident]["path"] in row["source_refs"]
                    and index[ident]["path"] not in restricted for ident in row["owner_ids"]),
                "invalid source owner")
        event = row["original_event_id"]
        if event is not None:
            if events is None:
                ledger = read_json(root / "state/events/registry.json")
                events = _identified([{"id": item["event_id"], **item} for item in ledger["events"]], "original event")
            # A historical observation keeps the same existing event and provenance. There is no new posting.
            require(event in events and event not in linked and source in events[event]["source_refs"]
                    and (row["recorded"] is None or (events[event]["campaign_year"], events[event]["campaign_day"])
                         == (row["recorded"]["year"], row["recorded"]["day"])), "historical event mismatch")
            linked.add(event)
    return records


def historical_view(records, persona, *, subject=None, gm=False):
    if not gm:
        return {"status": "unknown"}
    allowed = [row for row in records.values() if subject in (None, row["id"])
               and (not row["personas"] or persona in row["personas"])]
    return {"status": "references", "records": allowed, "owner_updates": ()}
