"""VLQS private, immutable adjudication. No writes, autonomous ticks or random jobs."""
from dataclasses import dataclass, replace

if __package__:
    from .agency import transition as agency_transition
    from .economy import cp
    from .factions import verify_operation
    from .guild_context import history
    from .living_guilds import eligible, review_offer
    from .validate import read_json, require
else:
    from agency import transition as agency_transition
    from economy import cp
    from factions import verify_operation
    from guild_context import history
    from living_guilds import eligible, review_offer
    from validate import read_json, require


def owners(root):
    """Private routing only. Never infer assignment state from index metadata."""
    indexed = {e["id"]: e["path"] for e in read_json(root / "index.json")["entries"]}
    routes = {k: v for k, v in indexed.items() if v.startswith("entities/quests/")}
    for cid, data in history(root).items():
        owner = data["owner"]
        path = indexed.get(owner, owner)
        require(routes.get(cid, path) == path and (root / path).is_file(), "conflicting contract owner")
        routes[cid] = path
    return routes


def live_id(identifier):
    return (isinstance(identifier, str) and bool(identifier.strip()) and identifier == identifier.strip()
            and not identifier.casefold().startswith("proposal-"))


@dataclass(frozen=True)
class Objective:
    key: str
    solutions: frozenset[str]
    prerequisites: frozenset[str] = frozenset()
    proof: frozenset[str] = frozenset()
    optional: bool = False
    quantity: int | None = None
    work_minutes: int | None = None


@dataclass(frozen=True)
class Terms:
    ref: str
    objectives: tuple[Objective, ...]
    gross_cp: int = 0
    partial_cp: int | None = None
    requirements: frozenset[str] = frozenset()
    deadline: str = "No deadline"
    due: int | None = None
    trigger: str | None = None
    submission: bool = False
    verification: bool = False
    withdrawal: bool = False
    commission_basis_cp: int | None = None
    partial_commission_basis_cp: int | None = None
    reimbursable: frozenset[str] = frozenset()
    benefits: frozenset[str] = frozenset()

    def check(self):
        cp(self.gross_cp)
        if self.partial_cp is not None:
            require(cp(self.partial_cp) <= self.gross_cp, "partial award exceeds agreement")
        if self.commission_basis_cp is not None:
            require(cp(self.commission_basis_cp) <= self.gross_cp, "invalid commission basis")
        if self.partial_commission_basis_cp is not None:
            require(self.partial_cp is not None and cp(self.partial_commission_basis_cp) <= self.partial_cp
                    and self.commission_basis_cp is not None, "invalid partial basis")
        require(self.ref and self.deadline in {"No deadline", "Fixed deadlines", "Estimated completion windows",
                "Flexible deadlines", "Event-dependent deadlines", "Seasonal deadlines", "Emergency deadlines"},
                "unknown timing terms")
        if self.deadline == "No deadline":
            require(self.due is None and not self.trigger, "unexpected clock")
        else:
            require((type(self.due) is int and self.due >= 0) or self.trigger, "missing deadline basis")
        remaining = {o.key: o.prerequisites for o in self.objectives}
        require(len(remaining) == len(self.objectives) and any(not o.optional for o in self.objectives),
                "distinct objectives including primary work required")
        primary = {o.key for o in self.objectives if not o.optional}
        for objective in self.objectives:
            require(objective.key and objective.solutions and (objective.optional or objective.prerequisites <= primary),
                    "optional work cannot gate primary resolution")
            for count in (objective.quantity, objective.work_minutes):
                require(count is None or type(count) is int and count > 0, "invalid objective quantity or time")
        while remaining:
            ready = {key for key, deps in remaining.items() if not deps}
            require(ready, "unknown prerequisite or cycle")
            remaining = {key: deps - ready for key, deps in remaining.items() if key not in ready}


@dataclass(frozen=True)
class Need:
    """Owner-supported world input. References can include habitat, business or social evidence."""
    key: str
    title: str
    category: str
    origin: str
    region: str
    place: str
    minute: int
    cause: str
    sources: frozenset[str]
    offer: Terms
    guild: str | None = None
    rank: str | None = None
    difficulty: str = "Unknown"
    predecessor: str | None = None
    party: str | None = None
    exclusive: bool | None = None


@dataclass(frozen=True)
class Quest:
    need: Need
    status: str
    minute: int
    terms: Terms | None = None
    participants: tuple[str, ...] = ()
    accepted_at: int | None = None
    started_at: int | None = None
    outcomes: tuple[tuple[str, str, str], ...] = ()
    receipts: tuple[str, ...] = ()
    events: tuple["Step", ...] = ()
    partial: bool = False
    approved_cp: int | None = None
    payment: str | None = None
    changes: tuple[Terms, ...] = ()
    progress: tuple[tuple[str, str, str], ...] = ()
    party: str | None = None


def opportunities(root, needs, *, region, place, minute, verified, available, resolved=(), authorized_play=False, guild_reviews=None):
    """Produce candidate opportunities only for evidenced local needs at this review time."""
    require(authorized_play is True and type(minute) is int, "no maintenance generation")
    schema = read_json(root / "state/quests/schema.json")
    existing = {key.casefold() for key in owners(root)}
    ranks = read_json(root / "state/guilds/schema.json")["vocabulary"]
    designs = read_json(root / "state/quests/proposals.json")
    reserved = {p["title"].casefold() for p in designs}
    offers = []
    for need in needs:
        require(live_id(need.key) and need.key.casefold() not in existing, "proposal, duplicate or historical ID")
        existing.add(need.key.casefold())
        if (need.region, need.place, need.minute) != (region, place, minute) or need.key not in available:
            continue
        if need.predecessor and need.predecessor not in resolved:
            continue
        require(need.title and need.title.strip().casefold() not in reserved and need.origin and region and place and need.cause in need.sources
                and need.offer.ref in need.sources and need.sources <= set(verified)
                and need.category in schema["categories"] and need.difficulty in schema["difficulty"],
                "unsupported world need or offer")
        require(need.rank is None or need.rank in ranks["ranks"] + ranks["attested_modifiers"],
                "unsupported recommendation")
        require((need.category == "Guild contracts") == bool(need.guild), "wrong Guild scope")
        if need.guild:
            details = (guild_reviews or {}).get(need.key)
            require(details and details["contract"]["contract_id"] == need.key
                    and details["contract"]["guild_ref"] == need.guild, "missing reviewed Guild offer")
            review_offer(root, **details)
        else:
            require(need.offer.commission_basis_cp is None, "no independent Guild deduction")
        need.offer.check()
        offers.append(Quest(need, "Available", minute))
    return tuple(offers)


# An edge permits consideration. Each step still needs a specific resolved event.
EDGES = {
    "Available": {"Discovered", "Accepted", "Expired", "Completed by another party"},
    "Discovered": {"Reviewed", "Negotiating", "Accepted", "Declined", "Expired", "Completed by another party"},
    "Reviewed": {"Negotiating", "Accepted", "Declined", "Postponed", "Expired", "Completed by another party"},
    "Negotiating": {"Accepted", "Declined", "Postponed", "Expired", "Completed by another party"},
    "Accepted": {"Active", "Withdrawn", "Postponed", "Disputed", "Expired"},
    "Active": {"Suspended", "Postponed", "Partially completed", "Objectives resolved", "Withdrawn",
               "Failed", "Abandoned", "Expired", "Disputed", "Unresolved"},
    "Suspended": {"Active", "Withdrawn", "Abandoned", "Expired", "Disputed"},
    "Postponed": {"Active", "Reviewed", "Withdrawn", "Expired"},
    "Partially completed": {"Submitted", "Verified", "Payment authorized", "Closed", "Disputed"},
    "Objectives resolved": {"Submitted", "Verified", "Payment authorized", "Closed", "Disputed"},
    "Submitted": {"Verified", "Disputed", "Unresolved"},
    "Verified": {"Payment authorized", "Closed", "Disputed"},
    "Payment authorized": {"Paid", "Disputed"},
    "Paid": {"Closed", "Disputed"},
    "Disputed": {"Active", "Unresolved", "Withdrawn"},
    "Unresolved": {"Disputed", "Active"},
}


@dataclass(frozen=True)
class Step:
    event: str
    action: str
    actor: str
    minute: int
    evidence: frozenset[str]


def reviewed(q, step, *, authorized_play, verified, decisions):
    """decisions binds each reviewed event to a quest, actor, action, time and supporting sources."""
    require(q.status not in {"Historical", "Proposed template", "Closed"}, "immutable quest reference")
    require(authorized_play is True and live_id(q.need.key) and step.actor and step.event and step.evidence
            and step.evidence <= set(verified) and step.event not in q.receipts
            and type(step.minute) is int and step.minute >= q.minute
            and decisions.get(step.event) == (q.need.key, step), "unverified, stale or repeated decision")
    return replace(q, minute=step.minute, receipts=q.receipts + (step.event,), events=q.events + (step,))


def agreed_reward(q):
    return q.terms.partial_cp if q.partial else q.terms.gross_cp


def advance(q, step, *, terms=None, participants=(), party=None, satisfied=(), exceptions=None,
            available=False, agreement=False, payment=None, outstanding=None, **review):
    next_q = reviewed(q, step, **review)
    target = step.action
    require(target in EDGES.get(q.status, ()), "invalid quest transition")
    current = q.terms
    if current and q.party == "crossroads-company" and target in {"Active", "Withdrawn", "Abandoned", "Postponed"}:
        require(step.actor == "garrun-flintbeard", "captain controls company assignments")
    if terms is not None:
        require(target == "Accepted", "use amendment for changed obligations")
    if target == "Accepted":
        require(not current and terms and agreement is True and terms.ref in step.evidence
                and participants and len(set(participants)) == len(participants)
                and eligible(terms_ref=terms.ref, required=terms.requirements, satisfied=satisfied,
                             available=available, verified=review["verified"], exceptions=exceptions),
                "acceptance requires eligible participants and agreed terms")
        require(not q.need.party or q.need.party == party, "different designated party")
        require(q.need.guild or terms.commission_basis_cp is None, "no independent commission")
        require(terms == q.need.offer or terms.ref != q.need.offer.ref, "changed terms need distinct evidence")
        if party == "crossroads-company":
            require(step.actor == "garrun-flintbeard", "Crossroads captain decides")
        require(party != "shadow-legion" and "shadow-legion" not in participants, "standing Legion assignments are separate")
        terms.check()
        next_q = replace(next_q, terms=terms, accepted_at=step.minute, participants=tuple(participants), party=party)
    elif target == "Completed by another party":
        require(q.need.exclusive is True and not current and step.actor in participants,
                "other work does not displace this assignment")
    elif target == "Reviewed":
        require(not current, "accepted work cannot revert to an offer")
    elif target == "Active":
        require(current and not q.payment and q.approved_cp is None, "no accepted or reopenable work")
        next_q = replace(next_q, started_at=q.started_at if q.started_at is not None else step.minute)
    elif target == "Withdrawn":
        require(current and (current.withdrawal or agreement is True), "withdrawal terms missing")
    elif target == "Expired":
        clock = current or q.need.offer
        require(clock.deadline not in {"No deadline", "Estimated completion windows"}
                and ((clock.due is not None and step.minute >= clock.due) or clock.trigger in step.evidence),
                "no established expiration")
    elif target in {"Objectives resolved", "Partially completed"}:
        done = {key for key, _, _ in q.outcomes}
        required = {o.key for o in current.objectives if not o.optional}
        partial = target == "Partially completed"
        require(bool(done & required) and (bool(required - done) == partial), "primary work mismatch")
        if partial:
            require(current.partial_cp is not None and agreement is True, "no agreed partial resolution")
            require(current.commission_basis_cp is None or current.partial_commission_basis_cp is not None,
                    "missing agreed partial commission basis")
        next_q = replace(next_q, partial=partial)
    elif target in {"Verified", "Payment authorized", "Closed"}:
        if current.submission:
            require(q.status in {"Submitted", "Verified", "Paid"}, "submission required")
        if target == "Payment authorized":
            require(agreed_reward(q) > 0 and (not current.verification or q.status == "Verified"),
                    "missing verification or agreed compensation")
            next_q = replace(next_q, approved_cp=agreed_reward(q))
        if target == "Closed":
            require(outstanding == () and (not current.verification or q.status in {"Verified", "Paid"})
                    and (not agreed_reward(q) or q.status == "Paid"), "unsettled obligations")
    elif target == "Paid":
        require(payment and payment.quest == q.need.key and payment.terms == current.ref
                and payment.gross == q.approved_cp and payment.outstanding == 0 and payment.transactions
                and set(payment.transactions) <= step.evidence, "actual settlement required")
        next_q = replace(next_q, payment=step.event)
    return replace(next_q, status=target)


def amend(q, step, terms, *, agreement, **review):
    changed = reviewed(q, step, **review)
    require(step.action == "amend" and agreement is True and q.status in {"Accepted", "Active", "Suspended"}
            and terms.ref in step.evidence and terms.ref != q.terms.ref, "unapproved change")
    require(q.need.guild or terms.commission_basis_cp is None, "no independent commission")
    require(q.party != "crossroads-company" or step.actor == "garrun-flintbeard", "captain negotiates")
    terms.check()
    prior = {o.key: o for o in q.terms.objectives}
    updated = {o.key: o for o in terms.objectives}
    require(all(updated.get(key) == prior[key] for key, _, _ in q.outcomes), "cannot rewrite played work")
    return replace(changed, terms=terms, changes=q.changes + (q.terms,))


def progress(q, step, key, observation, **review):
    """Retain a qualitative observation separately from an agreed finding."""
    changed = reviewed(q, step, **review)
    require(q.status == "Active" and step.actor in q.participants and step.action == f"progress:{key}"
            and observation in step.evidence and any(o.key == key for o in q.terms.objectives)
            and not any(k == key for k, _, _ in q.outcomes), "unsupported progress")
    return replace(changed, progress=q.progress + ((key, observation, step.event),))


def resolve(q, step, key, solution, *, quantity=None, worked_minutes=None, **review):
    changed = reviewed(q, step, **review)
    require(q.status == "Active" and step.action == f"resolve:{key}:{solution}"
            and step.actor in q.participants, "unassigned or inactive objective")
    obj = next((o for o in q.terms.objectives if o.key == key), None)
    done = {item[0] for item in q.outcomes}
    require(obj and key not in done and solution in obj.solutions and obj.proof <= step.evidence
            and obj.prerequisites <= done, "unsupported or repeated resolution")
    if obj.quantity is not None:
        require(type(quantity) is int and quantity >= obj.quantity, "missing objective quantity")
    if obj.work_minutes is not None:
        require(type(worked_minutes) is int and obj.work_minutes <= worked_minutes <= step.minute - q.started_at,
                "insufficient actual time")
    return replace(changed, outcomes=q.outcomes + ((key, solution, step.event),))


def independent(q, before, after, *, expertise, opportunity, faction=None, **authority):
    require(not q.participants or set(after["actor_ids"]) <= set(q.participants),
            "independent activity by unassigned actor")
    require(faction != "shadow-legion", "use the independent Legion owner for existing operations")
    require(before["objective_ref"] == q.need.key and expertise is True and opportunity is True,
            "unrelated activity, unavailable expertise or opportunity")
    if faction:
        verify_operation(before, after, faction=faction, **authority)
    else:
        agency_transition(before, after, **authority)


def check_record(root, kind, row, *, verified):
    """Validate a private interchange record, not a second persistent registry."""
    schema = read_json(root / "state/quests/schema.json")
    require(kind in {"quest", "objective"} and set(row) == set(schema[kind]), "unknown quest fields")
    sources = row["source_refs"]
    require(isinstance(sources, list) and sources and all(isinstance(ref, str) and ref in verified for ref in sources)
            and row["visibility"] in {"personal", "institutional", "public", "gm-only"}, "missing provenance")
    if kind == "objective":
        require(live_id(row["quest_ref"]) and row["objective_id"] and row["objective_description"]
                and row["objective_category"] in schema["objectives"], "invalid objective")
        quantity = row["required_quantity_where_established"]
        require(quantity is None or type(quantity) is int and quantity > 0, "invalid required quantity")
        return
    require(live_id(row["quest_id"]) and row["canonical_title"] and row["quest_category"] in schema["categories"]
            and row["quest_status"] in schema["states"] and row["quest_status"] != "Proposed template",
            "template or unrecognized quest")
    groups = [row[k] or [] for k in ("primary_objective_refs", "secondary_objective_refs", "hidden_objective_refs")]
    require(all(isinstance(group, list) for group in groups), "invalid objective references")
    refs = [key for group in groups for key in group]
    require(len(refs) == len(set(refs)) and all(isinstance(key, str) and key for key in refs),
            "overlapping objectives")
    require(not groups[2] or row["visibility"] == "gm-only", "private objective disclosure")
    if row["quest_status"] in {"Accepted", "Active", "Objectives resolved", "Verified", "Payment authorized", "Paid"}:
        require(groups[0] and row["assigned_participant_refs"], "missing obligations or participants")
    if row["quest_status"] == "Paid":
        require(row["payment_refs"] and set(row["payment_refs"]) <= set(verified), "unverified payment")
