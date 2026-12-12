"""Read-only VLUS projections and checks for privately adjudicated records."""
if __package__:
    from .factions import permits_action, faction_file, verify_operation
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, require
else:
    from factions import permits_action, faction_file, verify_operation
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, require

KINDS = set("organization affiliation contact reputation legal allegation contract provenance "
            "offer reliability clock obligation relationship".split())


def load(root, name):
    return read_json(root / "state/underworld" / (name + ".json"))


def context(root, persona, *, subject=None, kind=None, grants=(), disclosures=()):
    """Only reviewed summaries. Grants bind exact wording, including future external disclosures."""
    if not subject or kind not in KINDS or not persona:
        return []
    results = []
    for row in [*load(root, "references"), *disclosures]:
        if (row["subject"], row["kind"]) != (subject, kind) or row["persona"] not in (None, persona):
            continue
        if set(row) - {"persona", "subject", "kind", "summary", "owner"}:
            continue
        summary = row["summary"]
        if not isinstance(summary, str) or not summary.strip():
            continue
        if (persona, subject, kind, summary) in grants:
            results.append({"kind": kind, "subject": subject, "summary": summary})
    return results


def review_operation(root, before, after, *, faction, **authority):
    """Apply the VLFS operating-status gate before the original VLAS transition."""
    organizations = faction_file(root, "references")["organizations"]
    require(any(r["id"] == faction and r["operating_status"] == "active" for r in organizations),
            "no established active organization")
    require(before["objective_ref"] and before["objective_ref"] in authority["verified_sources"]
            and before["originating_system"] == "faction", "missing faction objective")
    verify_operation(before, after, faction=faction, **authority)


def check_record(root, kind, row, *, verified, delegation=None, available=False):
    """Validate one transient record. Verified refs come from the relevant owner review."""
    schema = load(root, "schema")
    fields = schema["fields"][kind]
    choices = schema["choices"]
    require(set(row) == set(fields) and row[fields[0]] and row["visibility"] in
            {"public", "personal", "restricted", "gm-only"}, "invalid record or audience")
    sources = row["source_refs"]
    require(isinstance(sources, list) and sources and all(isinstance(s, str) and s for s in sources)
            and set(sources) <= set(verified), "unverified source")

    def evidence(key):
        refs = row[key]
        return isinstance(refs, list) and bool(refs) and set(refs) <= set(sources)

    def needed(*keys):
        require(all(row[k] for k in keys), f"missing {kind} scope or evidence")

    for key in ("supporting_evidence", "contradictory_evidence", "corroborating_evidence",
                "evidence_refs", "outcome_refs", "legal_action_refs", "existing_restrictions"):
        if row.get(key):
            require(evidence(key), f"unsupported {key}")
    if kind in {"recognition", "heat"}:
        level = row["level" if kind == "heat" else "suspicion"]
        require(type(level) is int and 0 <= level <= 5, "invalid descriptive level")
    if kind == "recognition":
        needed("observing_actor_ref", "observed_persona_ref", "observation_time")
        require(row["visibility"] != "public" or not row["candidate_identity_ref"],
                "keep candidate identities private")
        require(row["observation_ref"] in sources and row["recognition_status"] in
                {"unknown", "suspected", "confirmed"}, "missing observation or invalid recognition")
        if row["suspicion"] >= 4 or row["recognition_status"] == "confirmed":
            require(evidence("supporting_evidence"), "unsupported inference")
        if row["recognition_status"] == "confirmed":
            needed("candidate_identity_ref", "prior_familiarity")
            require(row["confirmation_ref"] in sources and row["confirmation_ref"] != row["observation_ref"],
                    "resemblance alone cannot confirm identity")
    elif kind == "heat":
        needed("subject_ref", "jurisdiction_ref", "responsible_authority_ref")
        require(not row["level"] or evidence("attention_refs"), "undocumented attention")
        require(not row["warrants"] or evidence("warrants"), "unsupported warrant")
    elif kind == "legal":
        needed("jurisdiction_ref", "responsible_authority_ref")
        stage = row["stage"]
        require((row["subject_persona_ref"] or row["subject_organization_ref"]) and stage in
                {"accusation", "investigation", "charge", "finding", "punishment", "appeal",
                 "dismissal", "unresolved"}, "invalid legal scope")
        require(not row["confirmed_offense"] or stage in {"finding", "punishment", "appeal"}
                and evidence("outcome_refs"), "allegation cannot establish conduct")
        if stage in {"charge", "finding", "punishment", "dismissal"} or row["confirmed_offense"] or any(
                row[k] for k in ("legal_action_refs", "existing_restrictions", "outcome_refs")):
            authority = row["responsible_authority_ref"]
            require(evidence("evidence_refs") and row["decision_ref"] in sources and delegation and row["deciding_actor_ref"]
                    and permits_action(delegation, faction=authority, actor=row["deciding_actor_ref"], action=stage,
                                       jurisdiction=row["jurisdiction_ref"], verified_sources=sources,
                                       available=available), "missing local decision authority")
    elif kind == "reputation":
        needed("observer_ref", "persona_ref")
    elif kind == "intelligence":
        needed("originating_source", "subject_ref", "receiving_actor", "receiving_persona",
               "access_permissions", "information_category")
        require(row["reliability"] in choices["reliability"], "invalid claim reliability")
        if row["reliability"] in {"verified", "independently-corroborated"}:
            require(evidence("corroborating_evidence"), "missing corroboration")
    elif kind == "contract":
        require(all(row[k] in choices[k] for k in ("difficulty", "current_status")), "invalid contract")
        if row["current_status"] in {"accepted", "active", "partially-completed", "completed", "paid"}:
            needed("accepted_terms", "employer_ref")
        if row["current_status"] in {"completed", "partially-completed"}:
            require(evidence("outcome_refs"), "missing outcome")
        if row["payment_refs"] or row["current_status"] == "paid":
            require(evidence("payment_refs"), "missing actual payment")
    elif kind == "commerce":
        needed("item_ref", "custody", "provenance", "participants")
        require(row["provenance"] in choices["provenance"], "unknown provenance")
        if row["payment_ref"]:
            require(row["actual_price"] is not None and row["payment_ref"] in sources, "no settlement")
        if row["transfer_ref"]:
            require(row["owner_ref"] and row["transfer_ref"] in sources and row["provenance"] not in
                    {"disputed", "protected-evidence", "unresolved", "lost"}, "title needs review")
    elif kind == "auction":
        needed("item_ref", "seller_authority", "provenance")
        require(row["provenance"] in choices["provenance"], "unknown provenance")
        if row["transfer_ref"]:
            require(row["provenance"] not in {"disputed", "protected-evidence", "unresolved", "lost"},
                    "auction title needs review")
        if row["accepted_offer"] or row["settlement_ref"] or row["transfer_ref"]:
            require(evidence("verified_offers") and row["accepted_offer"] in row["verified_offers"],
                    "no verified accepted bid")
            for key in ("settlement_ref", "transfer_ref"):
                require(not row[key] or row[key] in sources, "unverified auction effect")
    elif kind == "appraisal":
        needed("item_ref", "ownership", "condition", "market_evidence")


EVENTS = {
    "observation": "discovery", "recognition": "discovery", "information": "discovery",
    "allegation": "discovery", "investigation": "discovery", "finding": "faction-operation",
    "reputation": "relationship-development", "relationship": "relationship-development",
    "acceptance": "quest-progression", "resolution": "quest-progression",
    "payment": "financial-transaction", "exchange": "business-operation",
    "provenance": "inventory-transfer", "development": "faction-operation",
}


def reconcile(root, previous, current, old_file, *, authorized_play, event_id, kind, persona,
              claim_id, owner_path, evidence, allow_calendar=False):
    """Check a resolved private effect against a complete shared ledger and original owners."""
    require(authorized_play is True and kind in EVENTS and evidence, "no maintenance effects")
    validate_ledger(root, current, private=True)
    verify_batch(previous, current, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    matches = [e for e in current["events"][len(previous["events"]):] if e["event_id"] == event_id]
    require(len(matches) == 1, "expected one fresh event")
    event = matches[0]
    changes = event["resource_changes"] + event["state_changes"]
    require(len([c for c in changes if c["claim_id"] == claim_id and c["owner_path"] == owner_path]) == 1,
            "ambiguous or missing owner claim")
    require(event["confirmation_status"] == "confirmed" and event["visibility"] == "gm-restricted"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["event_type"] == EVENTS[kind] and event["public_persona_id"] == persona
            and set(evidence) <= set(event["source_refs"]),
            "wrong event, persona, evidence or owner")
    if kind == "payment":
        require(any(c["claim_id"] == claim_id and c["domain"] == "finance" for c in changes),
                "payment must match finance claim")
    for domain, key in (("finance", "financial_transaction_refs"), ("inventory", "inventory_transaction_refs")):
        if event[key] or any(c["domain"] == domain for c in changes) or (domain == "finance" and kind == "payment"):
            require(event[key] and any(c["domain"] == domain for c in changes), "missing owner transaction")


def validate_underworld(root):
    rows = load(root, "references")
    owners = {e["id"] for e in read_json(root / "index.json")["entries"]}
    chronicle = "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
    require((root / chronicle).is_file(), "missing history")
    identities = read_json(root / "state/relationships/registry.json")["public_identity_refs"]
    require({"venom", "duskiel"} <= identities.keys() and "theron-ashvale" in owners,
            "missing original identity owners")
    seen = set()
    for row in rows:
        key = row["subject"], row["kind"], row["persona"]
        require(set(row) == {"subject", "kind", "persona", "owner", "summary"} and key not in seen
                and row["owner"] in owners | {chronicle} and row["kind"] in KINDS
                and row["persona"] in {None, "venom", "duskiel", "theron-ashvale", "blackscale"}
                and row["summary"], "invalid or duplicate underworld reference")
        seen.add(key)
    designs = {r["id"] for r in faction_file(root, "references")["organizations"]
               if r["category"] == "criminal-design" and r["operating_status"] == "proposed"}
    require(len(designs) == 8 and not designs.intersection(r["subject"] for r in rows),
            "review designs before activation")
    require({r["subject"] for r in rows if r["kind"] == "contract"} ==
            {"gilded-shipment"} | {i for i in owners if i.startswith("venom-lead-")}, "contract coverage")
    schema = load(root, "schema")
    require(set(schema["fields"]) == {"recognition", "heat", "legal", "reputation", "contract",
                                      "intelligence", "commerce", "auction", "appraisal"},
            "incomplete record dictionary")
    for choices in schema["choices"].values():
        require(choices and len(choices) == len(set(choices)), "invalid classification")
    for fields in schema["fields"].values():
        require(len(fields) == len(set(fields)) and {"visibility", "source_refs"} <= set(fields),
                "invalid field dictionary")


def review_commerce(root, records, *, verified, title_authority=(), prior_transactions=(),
                    prior_payments=(), prior_transfers=()):
    """Review a single settlement batch before VLILS staging. Never post balances or award title."""
    transactions, payments, transfers = map(set, (prior_transactions, prior_payments, prior_transfers))
    titles = set()
    for row in records:
        check_record(root, "commerce", row, verified=verified)
        for key, seen in (("transaction_id", transactions), ("payment_ref", payments), ("transfer_ref", transfers)):
            if row[key]:
                require(row[key] not in seen, "duplicate transaction effect")
                seen.add(row[key])
        if row["transfer_ref"]:
            item = row["item_ref"]
            require(item in title_authority and item not in titles, "missing or duplicate title authority")
            titles.add(item)
