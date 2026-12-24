"""Review culinary employment and shifts through established consent and agency."""
from dataclasses import dataclass

if __package__:
    from .agency import schedule_conflicts, validate_decision
    from .culinary_commerce import _evidence
    from .culinary_system import Evidence
    from .economy import cp
    from .validate import require
else:
    from agency import schedule_conflicts, validate_decision
    from culinary_commerce import _evidence
    from culinary_system import Evidence
    from economy import cp
    from validate import require


@dataclass(frozen=True)
class Employment:
    id: str
    employer: str
    employee: str
    role: str
    arrangement: str
    responsibilities: tuple[str, ...]
    status: str
    terms: Evidence
    acceptance: Evidence
    employer_authority: Evidence
    qualifications: tuple[str, ...] = ()
    agreed_compensation_cp: int | None = None
    schedule_ref: str | None = None
    duration_minutes: int | None = None
    accommodation_ref: str | None = None
    meals_ref: str | None = None
    attendance_refs: tuple[str, ...] = ()


def review_employment(registry, job, *, verified=(), qualifications=()):
    require(job.id and job.employer and job.employee and job.employer != job.employee
            and job.role in registry["roles"] and job.arrangement in registry["employment_arrangements"]
            and job.status in {"proposed", "active", "completed", "suspended", "ended", "declined"},
            "unsupported culinary employment")
    cp(job.agreed_compensation_cp, nullable=True)
    require(job.duration_minutes is None or type(job.duration_minutes) is int and job.duration_minutes > 0,
            "invalid work interval")
    qualified = set(job.qualifications) <= set(qualifications)
    confirmed = (job.status == "active" and qualified and bool(job.responsibilities)
                 and all(_evidence(fact, verified) for fact in (job.terms, job.acceptance, job.employer_authority))
                 and job.agreed_compensation_cp is not None and job.schedule_ref)
    return {"id": job.id, "status": "verified" if confirmed else "unresolved", "role": job.role,
            "needs_qualification": tuple(sorted(set(job.qualifications) - set(qualifications))),
            "employee": job.employee, "employer": job.employer, "recognized_rank": None}


@dataclass(frozen=True)
class Shift:
    id: str
    worker: str
    employment: str
    supervisor: str
    station: str
    location: str
    start: object
    end: object
    tools: frozenset[str]
    available: Evidence
    permission: Evidence
    rest: Evidence
    company: str | None = None
    command_ref: str | None = None


def review_shifts(shifts, jobs, *, verified=(), existing=(), station_capacity=None):
    require(len({shift.id for shift in shifts}) == len(shifts), "duplicate shift identity")
    verified = set(verified)
    station_capacity = station_capacity or {}
    require(all(type(n) is int and n > 0 for n in station_capacity.values()), "invalid staffing capacity")
    accepted, gaps = [], {}
    for shift in shifts:
        require(shift.start < shift.end and shift.station and shift.location and shift.supervisor, "invalid shift interval")
        job = jobs.get(shift.employment)
        command = (shift.company not in {"crossroads-company", "shadow-legion"}
                   or shift.command_ref in verified and (shift.company != "crossroads-company"
                                                        or shift.supervisor == "garrun-flintbeard"))
        if (not job or job["status"] != "verified" or shift.worker != job["employee"] or not command
                or shift.station not in station_capacity
                or not all(_evidence(fact, verified) for fact in (shift.available, shift.permission, shift.rest))):
            gaps[shift.id] = "authorization, employment, equipment, rest or staffing unverified"
        else:
            accepted.append(shift)
    planned = [{"activity_id": row.id, "current_status": "scheduled", "planned_start": row.start.stamp(),
                "estimated_duration": row.start.minutes_until(row.end), "actor_ids": [row.worker],
                "exclusive": True, "location_id": row.location} for row in accepted]
    schedule_conflicts([*existing, *planned])
    for row in accepted:
        overlap = [other for other in accepted if other.id != row.id and row.start < other.end and other.start < row.end]
        require(not any(row.tools & other.tools for other in overlap), "shared equipment is double-booked")
        points = {row.start, *(other.start for other in overlap if row.start <= other.start < row.end)}
        require(all(1 + sum(other.station == row.station and other.start <= time < other.end for other in overlap)
                    <= station_capacity[row.station] for time in points), "overlapping staff exceed station capacity")
    return {"shifts": tuple(accepted), "gaps": gaps}


def professional_evidence(registry, record, *, actor, persona, verified=(), previous_ids=()):
    require(record["id"] and record["id"] not in previous_ids and record["actor"] == actor
            and record["persona"] == persona and record["kind"] in registry["professional_evidence"],
            "invalid or repeated professional evidence")
    ready = (record["completed"] is True and _evidence(record["evidence"], verified)
             and record["start"] < record["end"])
    return {"status": "reviewable" if ready else "unresolved", "qualification": None, "rank": None,
            "record": record["id"], "source_refs": record["evidence"].refs if ready else ()}


def review_npc_opportunity(registry, action, decision, *, actor, agency_inputs, resources, consent,
                           verified=(), start=None, end=None):
    require(action in registry["opportunities"], "unknown culinary opportunity")
    if start is None or end is None or not start < end or not all(
            _evidence(fact, verified) for fact in (resources, consent)):
        return {"status": "unresolved"}
    validate_decision(decision, actor=actor, **agency_inputs)
    return {"status": "proposal-reviewed", "opportunity": action, "choice": decision["choice"],
            "outcome": None, "source_refs": resources.refs + consent.refs}


def expedition_meal_review(root, local, prep, plan, *, scope, elapsed_end, actor_commitments=(),
                           verified=(), route_access=None, verified_provisions=None, workspace=None):
    """Offer routine camp or wagon cooking only inside an independently available interval."""
    if __package__:
        from .everyday_life import activity_opportunities
        from .seasonal_life import load_catalog
    else:
        from everyday_life import activity_opportunities
        from seasonal_life import load_catalog
    require(scope in {"camp", "wagon", "settlement"} and plan["actor"] == prep.actor
            and plan["persona"] == prep.persona and prep.location == local.location_id,
            "meal planning must match the original traveler and location")
    facts = (route_access, verified_provisions, workspace)
    flags = [fact is not None and _evidence(fact, verified) for fact in facts]
    ready_interval = elapsed_end and elapsed_end > local.at and plan.get("total_minutes") is not None
    if ready_interval and plan["total_minutes"] > 0:
        slot = {"activity_id": "culinary-expedition-review", "current_status": "scheduled",
                "planned_start": local.at.stamp(), "estimated_duration": plan["total_minutes"],
                "actor_ids": [prep.actor], "exclusive": True, "location_id": local.location_id}
        schedule_conflicts([*actor_commitments, slot])
    resources = (("provisions",) if flags[1] else ()) + (("cooking-space",) if flags[2] else ())
    activities = activity_opportunities(load_catalog(root)["activities"], local, interests=("prepare-a-meal",),
                                        permissions=("use-of-space",) if flags[2] else (), resources=resources,
                                        location_verified=flags[0], viewer_id=prep.persona)
    ready = (all(flags) and ready_interval and plan["eligibility"] == "eligible"
             and plan["total_minutes"] <= local.at.minutes_until(elapsed_end))
    return {"status": "reviewable" if ready else "unresolved", "scope": scope, "activities": activities,
            "supplies_consumed": None, "departure": None}
