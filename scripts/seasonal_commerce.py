"""Seasonal market estimates and scheduling over existing commercial evidence."""
from dataclasses import dataclass

if __package__:
    from .campaign_calendar import CampaignMoment, integer, validate_range
    from .cultural_calendar import ScheduledEvent, event_occurrences, holiday_occurrences
    from .economy import cp
    from .economy_context import REFERENCES, build_economy_context
    from .holiday_registry import load_holidays
    from .living_travel import routes
    from .seasonal_ecology import seasonal_window
    from .validate import read_json
else:
    from campaign_calendar import CampaignMoment, integer, validate_range
    from cultural_calendar import ScheduledEvent, event_occurrences, holiday_occurrences
    from economy import cp
    from economy_context import REFERENCES, build_economy_context
    from holiday_registry import load_holidays
    from living_travel import routes
    from seasonal_ecology import seasonal_window
    from validate import read_json


AVAILABILITY = frozenset({
    "common", "seasonal", "limited", "scarce", "temporarily-unavailable", "imported", "special-order", "unknown",
})
MARKET_CAUSES = frozenset({
    "harvest", "growing-season", "weather", "route", "regional-production", "storage", "transport",
    "holiday", "population", "merchant", "scarcity", "contract",
})
EMPLOYMENT_KINDS = frozenset({"seasonal", "temporary", "permanent", "part-time", "apprenticeship", "contract"})
MAX_ADJUSTMENT_BPS = 3000


def communities(root, start, end, *, scope=None, persona=None, preparation=False):
    """Project adopted local holidays only, including preparation when requested."""
    return holiday_occurrences(load_holidays(root), start, end, context=scope, viewer_id=persona,
                               include_preparation=preparation)


@dataclass(frozen=True)
class MarketInfluence:
    cause: str
    direction: str
    sector: str
    location_id: str
    source_ref: str
    magnitude_bps: int
    windows: tuple[dict, ...] = ()
    holiday_id: str | None = None
    weather_tags: tuple[str, ...] = ()

    def __post_init__(self):
        if (self.cause not in MARKET_CAUSES or self.direction not in {
            "supply-up", "supply-down", "demand-up", "demand-down",
        } or not all((self.sector, self.location_id, self.source_ref))):
            raise ValueError("market influences need a recognized cause, direction, scope and source")
        integer(self.magnitude_bps, "market influence magnitude", 0, MAX_ADJUSTMENT_BPS)
        if self.cause == "holiday" and self.holiday_id is None:
            raise ValueError("holiday demand needs a particular locally adopted holiday")
        if self.cause == "weather" and not self.weather_tags:
            raise ValueError("weather effects need specific environmental evidence")

    def applies(self, local, sector, holiday_ids):
        environment = local.environment
        tags = set(environment.get("ground_conditions", ())) | set(environment.get("warnings", ()))
        return (self.location_id == local.location_id and self.sector == sector
                and (not self.windows or seasonal_window(self.windows, local) is True)
                and (self.holiday_id is None or self.holiday_id in holiday_ids)
                and (not self.weather_tags or tags.intersection(self.weather_tags)))


def market_outlook(local, sector, *, influences=(), holidays=(), reference=None, availability=None,
                   limit_bps=2000):
    """Estimate one sector, with sourced stock classification and an optional reference price."""
    integer(limit_bps, "seasonal market price bound", 0, MAX_ADJUSTMENT_BPS)
    if availability is not None and (availability["status"] not in AVAILABILITY or not availability["source_ref"]):
        raise ValueError("commercial availability needs a valid class and evidence")
    if reference is not None and (not cp(reference["amount_cp"]) or not reference["source_ref"]):
        raise ValueError("a seasonal estimate needs a positive sourced reference price")

    holiday_ids = {row.entry_id for row in holidays
                   if row.window.preparation_deadline <= local.at < row.window.end}
    applicable = list(dict.fromkeys(
        (row.cause, row.direction, row.source_ref, row.magnitude_bps)
        for row in influences if row.applies(local, sector, holiday_ids)
    ))
    supply = sum(magnitude * (1 if direction == "supply-up" else -1)
                 for _, direction, _, magnitude in applicable if direction.startswith("supply-"))
    demand = sum(magnitude * (1 if direction == "demand-up" else -1)
                 for _, direction, _, magnitude in applicable if direction.startswith("demand-"))
    effective = max(-limit_bps, min(limit_bps, demand - supply))
    estimate = None
    if reference is not None and applicable:
        estimate = (reference["amount_cp"] * (10000 + effective) + 5000) // 10000
    return {
        "sector": sector, "availability": dict(availability) if availability is not None else {"status": "unknown"},
        "market_signal": "forecast" if applicable else "unresolved",
        "supply_direction": "up" if supply > 0 else "down" if supply < 0 else "unchanged" if applicable else None,
        "demand_direction": "up" if demand > 0 else "down" if demand < 0 else "unchanged" if applicable else None,
        "influences": applicable, "reference_price": dict(reference) if reference is not None else None,
        "estimated_price_cp": estimate, "adjustment_bps": effective if applicable else None,
    }


def market_references(root, persona, *, market_id, price_ids=()):
    """Use the existing economy authority. Callers supply the relevant known price IDs."""
    view = build_economy_context(root, persona, market_id=market_id)
    wanted = set(price_ids)
    prices = read_json(root / REFERENCES)["price_observations"] if wanted else ()
    return {"market": view["market"], "price_references": [row for row in prices if row["price_id"] in wanted]}


def preservation_review(item, storage, *, elapsed_minutes=None, authorized_play=False):
    """Identify evidence or a review boundary without calculating or posting inventory losses."""
    if elapsed_minutes is not None:
        integer(elapsed_minutes, "storage elapsed minutes", 0)
    storage = storage or {}
    condition = storage.get("condition") if storage.get("source_ref") else None
    supported = item.get("preservation", ())
    method = storage.get("method")
    method_supported = method in supported if method is not None and supported else None
    if method == "validated-magic":
        method_supported = method_supported is True and bool(storage.get("capability_ref"))
    ready = (authorized_play is True and elapsed_minutes is not None and elapsed_minutes > 0
             and item.get("spoilage") is not None and condition is not None
             and (method is None or method_supported is True))
    return {"condition": condition, "method_supported": method_supported,
            "guidance": item.get("storage"), "spoilage_review": "owner-review" if ready else "unresolved"}


@dataclass(frozen=True)
class BusinessSlot:
    business_id: str
    kind: str
    event: ScheduledEvent

    def __post_init__(self):
        if not self.business_id or self.kind not in {
            "opening", "closure", "employee", "supplier", "delivery", "maintenance", "preparation", "service",
        }:
            raise ValueError("business slot needs a business and supported schedule kind")


def business_schedule(slots, business_id, start, end, *, persona=None, scope=None):
    validate_range(start, end)
    results = []
    for slot in slots:
        if slot.business_id == business_id:
            for result in event_occurrences([slot.event], start, end, viewer_id=persona, context=scope):
                results.append((slot.kind, result))
    return tuple(sorted(results, key=lambda row: (row[1].window.start, row[1].entry_id, row[0])))


def business_opening(slots, business_id, at, *, persona=None, scope=None):
    active = business_schedule(slots, business_id, at, at.add(minutes=1), persona=persona, scope=scope)
    kinds = {kind for kind, _ in active}
    return "scheduled-closed" if "closure" in kinds else "scheduled-open" if "opening" in kinds else "unknown"


@dataclass(frozen=True)
class EmploymentOpportunity:
    id: str
    business_id: str
    location_id: str
    profession: str
    kind: str
    event: ScheduledEvent
    skills: tuple[str, ...] = ()
    compensation_ref: str | None = None

    def __post_init__(self):
        if not all((self.id, self.business_id, self.location_id, self.profession)) or self.kind not in EMPLOYMENT_KINDS:
            raise ValueError("invalid employment opportunity")


def employment_opportunities(rows, local, end, *, persona=None, skills=None, scope=None):
    validate_range(local.at, end)
    return tuple(
        {"id": row.id, "profession": row.profession, "kind": row.kind, "business_id": row.business_id,
         "eligibility": (None if skills is None else set(row.skills) <= set(skills)),
         "compensation_ref": row.compensation_ref, "schedule": schedule}
        for row in rows if row.location_id == local.location_id
        if (schedule := event_occurrences([row.event], local.at, end, viewer_id=persona, context=scope))
    )


def festival_plan(root, checkpoint, *, persona):
    """Return the current plan's qualified targets to its specifically documented principals."""
    if persona not in {"duskiel", "venom"} or checkpoint["provenance"].get("session") not in {4, 5, 6, 7, 8}:
        return None
    path = "state/session4.json"
    register = read_json(root / path)
    record = next(row["record"] for row in register["register"] if row["id"] == "grand-festival")
    source_year = int(register["source"].split("/year", 1)[1].split("-", 1)[0])
    delivery, opening = record["target_days"]
    start = CampaignMoment(source_year, opening)
    holidays = holiday_occurrences(load_holidays(root), start, start.add(days=1), catalog=True)
    occurrence = next(item for item in holidays if item.entry_id == "grand-festival-of-dragons")
    closed = checkpoint["provenance"]["session"] >= 7
    return {
        "status": "completed" if closed else "planned", "supplier_delivery_confirmed": closed,
        "completion_source": "changes/chronicles/year862-days318-365-session-vii.md" if closed else None,
        "proposed_delivery_day": {"year": source_year, "day": delivery},
        "opening_day": {"year": source_year, "day": opening},
        "closing_day": {"year": source_year, "day": occurrence.window.end.add(days=-1).annual_day},
        "source_ref": path, "plan_id": "grand-festival",
        "preparation_review": () if closed else ("supplier correspondence", "food and beverage plans", "proposed staffing",
                               "wagon and horse logistics", "proposed stalls", "separate investment plans"),
    }


def trade_outlook(root, local, origin, destination, *, mode=None):
    """Route contextual weather through the existing transport authority."""
    return {
        "routes": routes(root, origin=origin, destination=destination, mode=mode),
        "road_conditions": local.travel.get("road_conditions"),
        "river_crossing_review": local.travel.get("river_crossing_review"),
        "weather_status": local.weather_status,
    }


def current_business_commitments(root, checkpoint, *, persona):
    """Identify current persona-scoped owners without copying business terms or balances."""
    routed = {
        "duskiel": ("duskiel-and-fenn-workshop-partnership", "duskiel-freight-operations",
                    "clearstream-irrigation", "grand-festival"),
        "venom": ("grand-festival",),
    }.get(persona, ())
    if not routed or checkpoint["provenance"].get("session") not in {4, 5, 6, 7, 8}:
        return ()
    source = "state/session4.json"
    known = read_json(root / source)["register"]
    return tuple({"id": row["id"], "title": row["name"], "source_ref": source}
                 for row in known if row["id"] in routed
                 and (checkpoint["provenance"]["session"] < 7 or row["id"] != "grand-festival"))
