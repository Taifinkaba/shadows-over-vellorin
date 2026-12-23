"""Verify usable kitchen stations and shared time reservations."""
from dataclasses import dataclass

if __package__:
    from .campaign_calendar import CampaignMoment, validate_range
    from .culinary_system import Evidence, Station
    from .validate import require
else:
    from campaign_calendar import CampaignMoment, validate_range
    from culinary_system import Evidence, Station
    from validate import require


@dataclass(frozen=True)
class KitchenStation:
    id: str
    capabilities: frozenset[str]
    serving_capacity: int | None
    staff_capacity: int | None
    access: Evidence
    working: Evidence
    source_ref: str
    tools: frozenset[str] = frozenset()
    fuel: Evidence = Evidence()
    water: Evidence = Evidence()
    ventilation: Evidence = Evidence()
    storage: Evidence = Evidence()
    restrictions: Evidence = Evidence()


@dataclass(frozen=True)
class Kitchen:
    id: str
    state: str
    category: str
    access: Evidence
    stations: tuple[KitchenStation, ...]
    engineering: Evidence = Evidence()


@dataclass(frozen=True)
class Reservation:
    id: str
    station: str
    start: CampaignMoment
    end: CampaignMoment
    workers: frozenset[str]
    resources: frozenset[str]
    authorized: Evidence


def review_stations(catalog, registry, kitchen, requests, *, existing=()):
    require(kitchen.id and kitchen.state in registry["kitchen_states"]
            and kitchen.category in catalog.ids("equipment_categories"), "unknown kitchen state or category")
    specs = {station.id: station for station in kitchen.stations}
    require(len(specs) == len(kitchen.stations), "duplicate kitchen station")
    for spec in specs.values():
        require(spec.capabilities <= catalog.ids("equipment_capabilities"), "unknown station capability")
        require(all(n is None or type(n) is int and n > 0 for n in (spec.serving_capacity, spec.staff_capacity)),
                "invalid station capacity")
    combined = (*existing, *requests)
    require(len({r.id for r in combined}) == len(combined), "duplicate station reservation")
    for reservation in combined:
        validate_range(reservation.start, reservation.end)
        require(reservation.start < reservation.end, "empty station reservation")
    output, missing = [], {}
    for wanted in requests:
        require(wanted.station in specs, "unknown kitchen station")
        spec = specs[wanted.station]
        resources = set(wanted.resources | spec.tools)
        conflicts = [other.id for other in combined if other.id != wanted.id and other.authorized.value is not False
                     and wanted.start < other.end and other.start < wanted.end
                     and (wanted.station == other.station or wanted.workers & other.workers
                          or resources & (other.resources | (specs[other.station].tools
                                                           if other.station in specs else frozenset())))]
        facts = (kitchen.access, spec.access, spec.working, spec.fuel, spec.water, spec.ventilation, spec.storage,
                 spec.restrictions, wanted.authorized)
        if kitchen.category == "runic-kitchen" or spec.capabilities & {
                "magical-temperature-control", "magical-isolation"}:
            facts += (kitchen.engineering,)
        denied = (kitchen.state != "operational" or any(fact.value is False for fact in facts)
                  or spec.staff_capacity is not None and len(wanted.workers) > spec.staff_capacity)
        complete = (all(fact.value is True for fact in facts) and wanted.workers and spec.source_ref
                    and spec.staff_capacity is not None and spec.serving_capacity is not None)
        if denied or not complete or conflicts:
            missing[wanted.id] = {"status": "ineligible" if denied else "unresolved",
                                  "conflicts": tuple(conflicts)}
            continue
        proof = tuple(dict.fromkeys(ref for fact in facts for ref in fact.refs))
        output.append(Station(spec.id, spec.capabilities, Evidence(True, proof), spec.serving_capacity,
                              spec.source_ref, kitchen.category, frozenset(resources | set(wanted.workers))))
    return {"stations": tuple(output), "restrictions": missing}
