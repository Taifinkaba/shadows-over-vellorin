"""Apply reviewed social events atomically. Replay performs no file writes."""
from copy import deepcopy

if __package__:
    from .relationships import bounds, calculate_relationship_delta, campaign_minutes, require, score
else:
    from relationships import bounds, calculate_relationship_delta, campaign_minutes, require, score

EVENT_TYPES = set("""first-meeting conversation shared-activity assistance gift favor promise
promise-fulfilled promise-broken disagreement conflict apology reconciliation shared-combat rescue
professional-cooperation personal-milestone romantic-milestone boundary-discussion agreement-change
boundary-violation identity-revelation separation reunion bereavement baseline-assessment
historical-reconciliation correction""".split())
COLLECTIONS = {"formal_statuses", "agreements", "gifts", "favors", "promises", "boundaries"}
ACTIVE_AGREEMENTS = {"accepted", "active", "amended"}
FAVOR_STATES = {"offered", "requested", "accepted", "declined", "in-progress", "fulfilled", "disputed", "canceled", "outcome-unknown"}
PROMISE_STATES = {"pending", "kept", "renegotiated", "canceled", "broken", "outcome-unknown"}


def validate_detail(detail, collection, participants):
    require(detail["source_refs"] and detail["id"], "detail requires identity and evidence")
    require(set(detail["participants"]) == set(participants), "detail participants differ from relationship")
    campaign_minutes(detail.get("established_at"))
    campaign_minutes(detail.get("deadline"))
    campaign_minutes(detail.get("ended_at"))
    require(detail.get("terms"), "detail terms or documented description required")
    if collection == "agreements" and detail["status"] in ACTIVE_AGREEMENTS:
        require(set(detail.get("accepted_by", [])) == set(participants), "agreement requires acceptance by all participants")
    if collection == "formal_statuses" and detail.get("requires_mutual_acceptance"):
        require(set(detail.get("accepted_by", [])) == set(participants), "formal status requires witnessed mutual acceptance")
    if collection == "promises":
        require(detail["status"] in PROMISE_STATES, "invalid promise status")
        if detail["status"] in {"kept", "broken"}:
            require(detail.get("outcome_refs"), "promise outcome requires actual evidence")
    if collection == "favors":
        require(detail["status"] in FAVOR_STATES, "invalid favor status")
    if collection == "gifts":
        require(detail.get("item_ref") and detail.get("transfer_source_refs"),
                "gift requires existing inventory or finance transfer evidence")


def apply_relationship_event(record, event, *, public=True):
    require(event["relationship_id"] == record["relationship_id"], "event belongs to another relationship")
    require(event["event_type"] in EVENT_TYPES and event["source_refs"], "event type or source evidence missing")
    require(event["event_id"] not in record["event_refs"], "duplicate event ID")
    require(not public or event.get("classification") != "synthetic", "synthetic event cannot enter canon")
    require(not public or event["visibility"] != "hidden", "hidden event requires private storage")
    when = campaign_minutes(event.get("occurred_at"))
    require(event["classification"] != "live" or when is not None, "live events require exact time")
    if event["event_type"] in {"identity-revelation", "boundary-violation"}:
        require(event.get("discovery_refs"), "contextual discovery or violation evidence required")
    if event.get("supersedes_event_id") is not None:
        require(event["event_type"] == "correction" and event["supersedes_event_id"] in record["event_refs"],
                "correction must name an earlier event on this relationship")
    result = deepcopy(record)
    direction = next((d for d in result["directions"] if d["perception_id"] == event.get("direction_ref")), None)
    edits = event.get("attribute_changes", [])
    directional_change = (edits or event.get("sentiments_added") or event.get("sentiments_resolved")
                          or event.get("assessment_changes"))
    require(not directional_change or direction is not None, "direction required for individual changes")
    if direction and direction["player_controlled"] and directional_change:
        require(event.get("player_authorization_refs"), "player-controlled changes require explicit authorization")
    seen = set()
    for change in edits:
        attribute = change["attribute"]
        require(attribute not in seen and attribute not in direction["non_applicable_attributes"],
                "repeated or non-applicable attribute")
        seen.add(attribute)
        actual = direction["attributes"].get(attribute)
        require(actual == change["before"] and type(actual) is type(change["before"]), "attribute before value differs")
        score(change["after"], *bounds(attribute))
        require(change["after"] is not None, "current score cannot be cleared through a delta")
        if actual is None:
            require(event["event_type"] == "baseline-assessment" and event.get("assessment_reason")
                    and change.get("applied_delta") is None, "baseline assessment requires reason and no numerical delta")
        else:
            consequential = event["event_type"] in {"boundary-violation", "promise-broken"} or event.get("consequential", False)
            expected = calculate_relationship_delta(attribute, actual, change["base_delta"],
                                                    change.get("compatibility"), change.get("repetition", 0),
                                                    consequential)
            require(all(type(change[k]) is type(expected[k]) and change[k] == expected[k]
                        for k in ("after", "applied_delta", "modifier", "unknown_compatibility_fallback")),
                    "computed relationship change differs")
        direction["attributes"][attribute] = change["after"]
    if direction:
        sentiments = direction["sentiments"]
        for sentiment in event.get("sentiments_added", []):
            require(sentiment["cause_event_id"] == event["event_id"] and sentiment["source_refs"],
                    "sentiment requires its actual cause and evidence")
            require(sentiment["owner_id"] == direction["source_id"] and sentiment["target_ref"] == direction["target_ref"],
                    "sentiment direction differs")
            require(not any(s["id"] == sentiment["id"] or (
                s["cause_event_id"], s["type"]) == (sentiment["cause_event_id"], sentiment["type"])
                            for s in sentiments), "duplicate sentiment")
            score(sentiment.get("intensity"), 1, 5)
            require(sentiment["status"] == "active" and sentiment["persistence"] in {
                "temporary", "fading", "persistent", "event-bound"}, "invalid sentiment persistence or status")
            created = campaign_minutes(sentiment.get("created_at"))
            expiry = campaign_minutes(sentiment.get("expires_at"))
            require(created is None or expiry is None or expiry >= created, "sentiment expires before creation")
            sentiments.append(deepcopy(sentiment))
        for ident in event.get("sentiments_resolved", []):
            found = next((s for s in sentiments if s["id"] == ident and s["status"] == "active"), None)
            require(found is not None, "only an existing active sentiment can be resolved")
            found.update(status="resolved", resolution_event_id=event["event_id"])
        for field, value in event.get("assessment_changes", {}).items():
            require(field in {"first_impression", "compatibility", "satisfaction", "dynamics", "companionship"},
                    "unsupported assessment field")
            if field == "first_impression":
                require(direction[field] is None or event["event_type"] == "correction",
                        "a first impression requires correction to replace it")
            direction[field] = deepcopy(value)
        if event["classification"] == "live" and event["event_type"] not in {"baseline-assessment", "correction"}:
            direction["last_interaction_at"] = event["occurred_at"]
            if directional_change:
                direction["last_meaningful_event_at"] = event["occurred_at"]
        if event["event_type"] == "baseline-assessment":
            direction["last_assessment_at"] = event["occurred_at"]
    for change in event.get("detail_changes", []):
        collection = change["collection"]
        require(collection in COLLECTIONS, "unknown detail collection")
        value = change["value"]
        validate_detail(value, collection, record["participants"])
        details = result[collection]
        previous = next((row for row in details if row["id"] == value["id"]), None)
        require((previous["status"] if previous else None) == change.get("before_status"),
                "detail before status differs")
        if previous is not None:
            details.remove(previous)
        details.append(deepcopy(value))
    result["event_refs"].append(event["event_id"])
    return result


def replay_relationship_events(baselines, events, *, public=True):
    records = deepcopy(baselines)
    seen = set()
    superseded = set()
    last_live = None
    for event in events:
        ident = event["event_id"]
        require(ident not in seen, "duplicate ledger event ID")
        prior = event.get("supersedes_event_id")
        require(prior is None or prior not in superseded, "event already superseded")
        when = campaign_minutes(event.get("occurred_at"))
        # Historical annotations may have incomplete dates. Live entries are ordered as played.
        if event["classification"] == "live":
            require(when is not None and (last_live is None or when >= last_live), "live ledger event out of order")
            last_live = when
        target = event["relationship_id"]
        require(target in records, "event references unknown relationship")
        records[target] = apply_relationship_event(records[target], event, public=public)
        seen.add(ident)
        if prior is not None:
            superseded.add(prior)
    return records
