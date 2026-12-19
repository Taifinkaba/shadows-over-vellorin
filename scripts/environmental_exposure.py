"""Weather-based clothing and exposure candidates on the existing campaign clock."""
from copy import deepcopy
from dataclasses import replace
from math import exp
from pathlib import Path
import json

if __package__:
    from .campaign_calendar import CampaignMoment
    from .clothing import ClothingCatalog, DIRECTORY, LAYERS, ROOT, _owned, _property, nonblank, protection
    from .combat_conditions import stage_condition
    from .inventory import Change, item_index, stage
    from .validate import read_json
    from .weather import environment_inputs
else:
    from campaign_calendar import CampaignMoment
    from clothing import ClothingCatalog, DIRECTORY, LAYERS, ROOT, _owned, _property, nonblank, protection
    from combat_conditions import stage_condition
    from inventory import Change, item_index, stage
    from validate import read_json
    from weather import environment_inputs

ACTIVITY = {"rest": -1.0, "light": 0.0, "moderate": 2.5, "heavy": 5.0, "strenuous": 8.0}
SHELTERS = ("outdoors", "building", "inn", "house", "tent", "wagon", "caravan", "cave",
            "forest-cover", "campfire", "heating", "ventilation", "magical-barrier")
MAGIC = ("thermal-regulation", "insulation", "waterproofing", "wind-resistance", "ventilation",
         "moisture-removal", "self-drying", "environmental-monitoring", "temperature-stabilization",
         "environmental-barrier")
MAGIC_SCOPE = {
    "thermal-regulation": {"thermal_c"}, "temperature-stabilization": {"thermal_c"},
    "insulation": {"insulation_clo"}, "waterproofing": {"rain_block"},
    "wind-resistance": {"wind_block"}, "ventilation": {"ventilation"},
    "moisture-removal": {"drying"}, "self-drying": {"drying"},
    "environmental-monitoring": set(), "environmental-barrier": {"rain_block", "wind_block", "insulation_clo"},
}
OUTDOORS = dict(kind="outdoors", rain_block=0, wind_block=0, shade=0, temperature_offset_c=0,
                ventilation=1, source_ref="verified open-air scene")


def _clamp(value, high=1.0):
    return min(high, max(0, value))


def _weighted_product(a, b):
    return None if a is None or b is None else a * b


def _window(start, end):
    if not isinstance(start, CampaignMoment) or not isinstance(end, CampaignMoment):
        raise ValueError("exposure intervals require campaign dates")
    minutes = start.minutes_until(end)
    if not 0 < minutes <= 60:
        raise ValueError("exposure requires an authorized interval of at most one hour")
    return minutes


def _approach(current, gain, loss, hours):
    """Approach the steady moisture level over a constant exposure interval."""
    if current is None or gain is None or loss is None:
        return None
    rate = gain + loss
    if not rate:
        return current
    target = gain / rate
    return _clamp(target + (current - target) * exp(-rate * hours))


def shielding(catalog, record, *, evidence=()):
    """Return independently evidenced shelter factors, preserving unknowns."""
    if record is None:
        return dict.fromkeys(OUTDOORS)
    catalog.validate("shelter", record)
    if record["source_ref"] not in evidence:
        return dict.fromkeys(OUTDOORS) | {"kind": record["kind"]}
    return deepcopy(record)


def _weather(projection):
    if projection is None:
        return dict(temperature_c=None, apparent_temperature_c=None, wind_m_s=None,
                    precipitation_mm_h=None, humidity_percent=None, solar=None, warnings=())
    result = environment_inputs(projection)
    light = projection.get("illumination") or {}
    cloud = projection["air"].get("cloud_percent")
    if light.get("astronomical_light") in {"night", "astronomical twilight"}:
        solar = 0.
    elif light.get("astronomical_score") is None or cloud is None:
        solar = None
    else:
        solar = light["astronomical_score"] * (1 - 0.7 * cloud / 100)
    return dict(result, solar=solar)


def _effects(catalog, claims, actor, items, at, trusted):
    totals = dict(thermal_c=0., insulation_clo=0., rain_block=0., wind_block=0.,
                  ventilation=0., drying=0.)
    named = set()
    references = set()
    by_item = {row["item_id"]: row["garment"] for row in items}
    for row in claims:
        catalog.validate("magic", row)
        if row["id"] in references:
            raise ValueError("duplicate environmental magical claim")
        if row["start"] >= row["end"] or not row["effects"].keys() <= MAGIC_SCOPE[row["category"]]:
            raise ValueError("environmental effects exceed their certified scope")
        references.add(row["id"])
        if (row["actor_id"] != actor or not row["start"] <= at < row["end"]
                or row["source_ref"] not in trusted or row["id"] not in trusted):
            continue
        if row["item_id"] is not None:
            item = by_item.get(row["item_id"])
            if item is None or row["enchantment"] not in item["enchantments"]:
                continue
        named.add(row["category"])
        for key, amount in row["effects"].items():
            # Equivalent certified effects never stack. Use the strongest in each direction.
            if key == "thermal_c":
                if abs(amount) > abs(totals[key]):
                    totals[key] = amount
            else:
                totals[key] = max(amount, totals[key])
    return totals, tuple(sorted(named))


def _air(weather, shelter, magic):
    def combined(key):
        part = shelter[key]
        return None if part is None else 1 - (1 - part) * (1 - magic[key])
    ventilation = shelter["ventilation"]
    air = weather["temperature_c"]
    ambient = shelter.get("measured_temperature_c")
    if ambient is None and air is not None and shelter["temperature_offset_c"] is not None:
        ambient = air + shelter["temperature_offset_c"]
    rain = combined("rain_block")
    wind = shelter["wind_block"]
    return dict(
        temperature_c=ambient, apparent_temperature_c=weather["apparent_temperature_c"],
        wind_m_s=_weighted_product(weather["wind_m_s"], None if wind is None else 1 - wind),
        precipitation_mm_h=_weighted_product(weather["precipitation_mm_h"], None if rain is None else 1 - rain),
        humidity_percent=weather["humidity_percent"],
        solar=_weighted_product(weather["solar"], None if shelter["shade"] is None else 1 - shelter["shade"]),
        ventilation=None if ventilation is None else max(ventilation, magic["ventilation"]),
        source=shelter["source_ref"],
    )


def _moisture(rows, environment, activity, immersion, magic, hours, *, worn=True):
    wetness = {}
    cover = {}
    rain = environment["precipitation_mm_h"]
    humidity = environment["humidity_percent"]
    temperature, wind, solar, ventilation = (environment[key] for key in
                                               ("temperature_c", "wind_m_s", "solar", "ventilation"))
    for row in sorted(rows, key=lambda row: (-LAYERS.index(row["garment"]["layer"]), row["item_id"])):
        garment = row["garment"]
        water_resistance = _property(row, "water_resistance")
        absorption = _property(row, "moisture_absorption")
        drying = _property(row, "drying_rate")
        regions = garment["coverage"]
        prior = [cover.get(region, 1.) * part if cover.get(region, 1.) is not None else None
                 for region, part in regions.items()]
        exposed = sum(prior) / sum(regions.values()) if all(x is not None for x in prior) else None
        gain = None
        if all(value is not None for value in (rain, exposed, water_resistance, absorption, temperature)):
            rain_gain = (rain / 7) * exposed * (1 - water_resistance) * (0.2 + 0.8 * absorption)
            sweat = max(0., temperature + activity - 17) * 0.006 * absorption if worn else 0
            gain = rain_gain + sweat + (2.5 * absorption if immersion else 0)
        loss = None
        if all(value is not None for value in (humidity, temperature, wind, solar, ventilation, drying)):
            loss = drying * (0.15 + 0.55 * (1 - humidity / 100) + max(0, temperature) / 90
                             + min(wind / 20, 0.6) + 0.45 * solar) * ventilation
            if temperature < 0:
                loss *= 0.25
            loss += magic["drying"]
        wetness[row["item_id"]] = _approach(row["wetness"], gain, loss, hours)
        for region, fraction in regions.items():
            outer = cover.get(region, 1.)
            cover[region] = (_weighted_product(outer, 1 - fraction * water_resistance)
                             if water_resistance is not None else None)
    return wetness


def thermal_comfort(physiology, protection_view, air, activity, magic):
    """A configurable fictional planning index, in Celsius-equivalent degrees."""
    fields = ("temperature_c", "humidity_percent", "wind_m_s", "solar", "ventilation")
    if physiology is None or protection_view is None:
        return None, ("verified physiology or complete outfit assessment unavailable",)
    missing = [key for key in fields if air[key] is None]
    missing += [key for key in ("insulation_clo", "wind_resistance", "breathability")
                if protection_view[key] is None]
    if missing:
        return None, tuple(missing)
    dry_temp, humidity, wind, solar, ventilation = (air[key] for key in fields)
    insulation = protection_view["insulation_clo"] + physiology["native_insulation_clo"] + magic["insulation_clo"]
    wind_block = 1 - (1 - protection_view["wind_resistance"]) * (1 - magic["wind_block"])
    wind_loss = 0.48 * wind * (1 - wind_block) / (1 + 0.3 * insulation)
    humidity_gain = max(0, dry_temp - 18) * humidity / 270
    ventilation_gain = 0.9 * ventilation * protection_view["breathability"]
    value = dry_temp + 4.4 * insulation + activity + 3.5 * solar + humidity_gain - wind_loss - ventilation_gain
    return value + magic["thermal_c"] + physiology["health_offset_c"], ()


def _severity(index, physiology, cold_load, heat_load):
    cold = max(0, physiology["comfort_low_c"] - index - physiology["cold_resistance_c"])
    heat = max(0, index - physiology["comfort_high_c"] - physiology["heat_resistance_c"])
    stress = max(cold_load, heat_load)
    if stress >= physiology["danger_degree_hours"]:
        return "dangerous-exposure"
    if stress >= physiology["stress_degree_hours"]:
        return "significant-cold-stress" if cold_load >= heat_load else "significant-heat-stress"
    if cold > 0:
        return "uncomfortably-cold" if cold > 4 else "slightly-cool"
    if heat > 0:
        return "uncomfortably-warm" if heat > 4 else "slightly-warm"
    return "comfortable"


def _risk(severity, cold, heat):
    if severity not in {"significant-cold-stress", "significant-heat-stress", "dangerous-exposure"}:
        return ()
    if cold >= heat:
        return ("dexterity-review", "endurance-review", "fatigue-review", "seek-shelter", "rest-review") + (
            ("frostbite-risk", "hypothermia-risk") if severity == "dangerous-exposure" else ())
    return ("water-requirements-review", "perspiration", "endurance-review", "fatigue-review", "rest-review") + (
        ("dehydration-risk", "heat-exhaustion-risk", "severe-heat-illness-risk") if severity == "dangerous-exposure" else ())


def _authorize(context, actor, event_id, evidence):
    if (context.get("actor") != actor or context.get("authorized_play") is not True
            or context.get("resolved") is not True or not evidence
            or not set(evidence) <= set(context.get("verified_evidence", ()))):
        raise ValueError("exposure requires resolved authorized play and verified evidence")
    nonblank(event_id, "exposure requires a unique event identifier")


class Exposure:
    """Private save owner for outfit references, measured wetness and exposure history."""

    def __init__(self, catalog):
        self.catalog = catalog

    @classmethod
    def load(cls, root=ROOT):
        return cls(ClothingCatalog.load(root))

    @staticmethod
    def empty():
        return dict(schema_version=1, outfits={}, garments={}, actors={}, records=[])

    def validate_state(self, state):
        self.catalog.validate("state", state)
        if any(key != value["id"] for key, value in state["outfits"].items()):
            raise ValueError("saved outfit index mismatch")
        previous = {}
        seen = set()
        for record in state["records"]:
            if (record["id"] in seen or record["start"] < previous.get(record["actor_id"], 0)
                    or not 0 < record["end"] - record["start"] <= 60):
                raise ValueError("invalid or duplicated exposure interval")
            seen.add(record["id"])
            previous[record["actor_id"]] = record["end"]
        if set(previous) != state["actors"].keys() or any(
                value["last_at"] != previous[key] for key, value in state["actors"].items()):
            raise ValueError("exposure record and latest actor snapshot disagree")

    def restore(self, path):
        state = read_json(path)
        self.validate_state(state)
        return state

    def review_close(self, state, last_played):
        self.validate_state(state)
        if not isinstance(last_played, CampaignMoment):
            raise ValueError("exposure close requires the final played instant")
        if any(row["last_at"] > last_played.absolute_minute for rows in (state["actors"], state["garments"])
               for row in rows.values()):
            raise ValueError("exposure continues past the campaign close")
        return (json.dumps(state, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

    def record_wetness(self, state, inventory, actor, ident, moment, value, *, source_ref, context):
        """Record a measured or explicitly established initial wetness after scene verification."""
        self.validate_state(state)
        _authorize(context, actor, source_ref, (source_ref,))
        self.catalog.validate("wetness", value)
        item = item_index(inventory.items).get(ident)
        if (not isinstance(moment, CampaignMoment) or not _owned(item, actor)
                or self.catalog.garment(item) is None or ident not in context.get("reachable_items", ())):
            raise ValueError("wetness requires a reachable owned garment and a known moment")
        prior = state["garments"].get(ident)
        if prior and prior["last_at"] >= moment.absolute_minute:
            raise ValueError("wetness measurement is stale or duplicated")
        result = deepcopy(state)
        result["garments"][ident] = dict(wetness=value, last_at=moment.absolute_minute, source_ref=source_ref)
        return result

    def assess(self, state, inventory, actor, body, *, projection=None, shelter=None,
               physiology=None, activity="light", fit_reviews=None, occupied=(), magic=(),
               at=None, verified_evidence=(), worn_ids=None):
        """Read-only plan or current view. Unknown inputs never assert comfort."""
        self.catalog.validate("body", body)
        if physiology is not None:
            self.catalog.validate("physiology", physiology)
            if (physiology["comfort_low_c"] > physiology["comfort_high_c"]
                    or physiology["stress_degree_hours"] >= physiology["danger_degree_hours"]):
                raise ValueError("invalid physiological thresholds")
            if not physiology["source_ref"] in verified_evidence:
                physiology = None
        if activity not in ACTIVITY:
            raise ValueError("unsupported activity intensity")
        entries = item_index(inventory.items)
        ids = worn_ids if worn_ids is not None else [
            item.item_id for item in entries.values()
            if item.owner == actor and item.equipped and self.catalog.garment(item) is not None]
        moisture = {ident: state["garments"][ident]["wetness"] for ident in ids if ident in state["garments"]}
        confirmed_fits = {ident: review for ident, review in (fit_reviews or {}).items()
                          if review.get("source_ref") in verified_evidence}
        confirmed_gear = [row for row in occupied if row.get("source_ref") in verified_evidence]
        wear = self.catalog.inspect(inventory, actor, ids, body, wetness=moisture,
                                    fit_reviews=confirmed_fits, occupied=confirmed_gear)
        other_gear = any(item.owner == actor and item.equipped and self.catalog.garment(item) is None
                         for item in entries.values())
        if other_gear and (not confirmed_gear or any(row.get("thermal") is None for row in confirmed_gear)):
            wear["protection"] = None
        shelter_view = shielding(self.catalog, shelter, evidence=verified_evidence)
        at = at.absolute_minute if isinstance(at, CampaignMoment) else None
        effects, applied = _effects(self.catalog, magic if at is not None else (), actor,
                                    wear["items"], at or 0, verified_evidence)
        weather = _weather(projection)
        air = _air(weather, shelter_view, effects)
        index, unknown = thermal_comfort(physiology, wear["protection"], air, ACTIVITY[activity], effects)
        actor_state = state["actors"].get(actor) or dict(cold_degree_hours=0., heat_degree_hours=0., uncertain_minutes=0)
        severity = (_severity(index, physiology, actor_state["cold_degree_hours"], actor_state["heat_degree_hours"])
                    if index is not None else "uncertain")
        return dict(comfort=severity, thermal_index_c=round(index, 4) if index is not None else None,
                    uncertainty=unknown, protection=wear["protection"], outfit_issues=wear["issues"],
                    body_view=wear["items"], gear_view=wear["gear"], environment=air, activity=activity,
                    risks=_risk(severity, actor_state["cold_degree_hours"], actor_state["heat_degree_hours"]),
                    applied_magic=applied, magic_factors=effects,
                    physiology=deepcopy(physiology), accumulated=deepcopy(actor_state),
                    equipment_uncertain=other_gear and wear["protection"] is None)

    def recommend(self, state, inventory, actor, body, *, season=None, occasion=None, **assessment):
        """Compare locally owned outfits for the proposed weather and activity."""
        items = {item.item_id for item in inventory.items if _owned(item, actor)}
        options = []
        for outfit in state["outfits"].values():
            if outfit["owner_id"] != actor or not set(outfit["item_ids"]) <= items:
                continue
            view = self.assess(state, inventory, actor, body, worn_ids=outfit["item_ids"], **assessment)
            if view["outfit_issues"]:
                continue
            options.append(dict(
                id=outfit["id"], comfort=view["comfort"], risks=view["risks"], uncertainty=view["uncertainty"],
                seasonal_match=None if season is None or not outfit["seasons"] else season in outfit["seasons"],
                social_match=None if occasion is None or not outfit["occasions"] else occasion in outfit["occasions"],
                preferred=outfit["preferred"],
            ))
        rank = ("comfortable", "slightly-cool", "slightly-warm", "uncomfortably-cold",
                "uncomfortably-warm", "significant-cold-stress", "significant-heat-stress",
                "dangerous-exposure", "uncertain")
        return tuple(sorted(options, key=lambda row: (rank.index(row["comfort"]),
                            row["social_match"] is False, row["seasonal_match"] is False,
                            row["preferred"] is not True, row["id"])))

    def advance(self, state, inventory, actor, body, start, end, *, event_id, evidence, context,
                projection=None, shelter=None, physiology=None, activity="light", fit_reviews=None,
                occupied=(), magic=(), immersion=False):
        """Stage a private candidate for a single weather period during authorized play."""
        self.validate_state(state)
        _authorize(context, actor, event_id, evidence)
        minutes = _window(start, end)
        lo, hi = start.absolute_minute, end.absolute_minute
        if type(immersion) is not bool or (immersion and not context.get("verified_immersion")):
            raise ValueError("immersion requires resolved scene evidence")
        if any(row["id"] == event_id for row in state["records"]):
            raise ValueError("duplicate exposure event")
        prior = state["actors"].get(actor)
        if prior and prior["last_at"] > lo:
            raise ValueError("overlapping exposure intervals")
        if projection is not None and (projection.get("time") != start.stamp()
                or (projection.get("expected_end") is not None and projection["expected_end"] < hi)):
            raise ValueError("weather must cover the authorized exposure interval")
        for claim in magic:
            self.catalog.validate("magic", claim)
            trusted = context["verified_evidence"]
            if (claim["actor_id"] == actor and {claim["id"], claim["source_ref"]} <= set(trusted)
                    and (lo < claim["start"] < hi or lo < claim["end"] < hi)):
                raise ValueError("split the exposure interval at a magical transition")
        view = self.assess(state, inventory, actor, body, projection=projection, shelter=shelter,
                           physiology=physiology, activity=activity, fit_reviews=fit_reviews,
                           occupied=occupied, magic=magic, at=start,
                           verified_evidence=context["verified_evidence"])
        if view["outfit_issues"]:
            raise ValueError("resolve the equipped outfit compatibility before staging exposure")
        rows = view["body_view"]
        if any(row["item_id"] not in context.get("reachable_items", ()) for row in rows):
            raise ValueError("equipped garments must be accessible to the current actor")
        if any(state["garments"].get(row["item_id"], {}).get("last_at", 0) > lo for row in rows):
            raise ValueError("a garment has overlapping exposure or maintenance")
        damp = _moisture(rows, view["environment"], ACTIVITY[activity], immersion, view["magic_factors"], minutes / 60)
        next_state = deepcopy(state)
        for ident, value in damp.items():
            next_state["garments"][ident] = dict(wetness=value, last_at=hi, source_ref=event_id)
        effective = [dict(row, wetness=(row["wetness"] + damp[row["item_id"]]) / 2
                          if row["wetness"] is not None and damp[row["item_id"]] is not None else None)
                     for row in rows]
        effective_protection = (protection([*effective, *view["gear_view"]], body["regions"])
                                if not view["equipment_uncertain"] else None)
        index, unknown = thermal_comfort(view["physiology"], effective_protection,
                                         view["environment"], ACTIVITY[activity], view["magic_factors"])
        prior = view["accumulated"]
        cold, heat = prior["cold_degree_hours"], prior["heat_degree_hours"]
        uncertainty = prior["uncertain_minutes"] + max(0, lo - prior.get("last_at", lo))
        if index is None:
            severity = "uncertain"
            uncertainty += minutes
        else:
            spec = view["physiology"]
            cold_delta = spec["comfort_low_c"] - index - spec["cold_resistance_c"]
            heat_delta = index - spec["comfort_high_c"] - spec["heat_resistance_c"]
            recovery = spec["recovery_degree_hours_per_hour"]
            cold = max(0, cold + (cold_delta if cold_delta > 0 else -recovery) * minutes / 60)
            heat = max(0, heat + (heat_delta if heat_delta > 0 else -recovery) * minutes / 60)
            severity = _severity(index, spec, cold, heat)
        next_state["actors"][actor] = dict(last_at=hi, cold_degree_hours=round(cold, 6),
                                          heat_degree_hours=round(heat, 6), uncertain_minutes=uncertainty,
                                          severity=severity)
        next_state["records"].append(dict(id=event_id, actor_id=actor, start=lo, end=hi, severity=severity,
                                          evidence=list(evidence), weather_id=projection.get("id") if projection else None,
                                          risks=list(_risk(severity, cold, heat)), uncertainty=list(unknown),
                                          qualified_physio=view["physiology"]["status"] if view["physiology"] else None))
        self.validate_state(next_state)
        return next_state

    def dry_garment(self, state, inventory, actor, ident, start, end, *, projection,
                    shelter, event_id, evidence, context):
        """Track passive drying of an owned, accessible garment during resolved work."""
        self.validate_state(state)
        _authorize(context, actor, event_id, evidence)
        minutes = _window(start, end)
        item = item_index(inventory.items).get(ident)
        previous = state["garments"].get(ident)
        if (not _owned(item, actor) or not previous or item.equipped
                or ident not in context.get("reachable_items", ())
                or previous["last_at"] > start.absolute_minute
                or self.catalog.garment(item) is None):
            raise ValueError("drying requires a reachable unequipped garment and prior wetness record")
        if projection is not None and (projection.get("time") != start.stamp()
                or (projection.get("expected_end") is not None and projection["expected_end"] < end.absolute_minute)):
            raise ValueError("weather must cover the clothing maintenance interval")
        effects, _ = _effects(self.catalog, (), actor, (), 0, ())
        exposure = _air(_weather(projection), shielding(self.catalog, shelter, evidence=evidence), effects)
        garment = self.catalog.garment(item)
        row = dict(item_id=ident, garment=garment, wetness=previous["wetness"], integrity=item.integrity,
                   maximum_integrity=item.maximum_integrity, condition=item.condition)
        moisture = _moisture((row,), exposure, 0, False, effects, minutes / 60, worn=False)
        updated = deepcopy(state)
        updated["garments"][ident] = dict(last_at=end.absolute_minute, wetness=moisture[ident], source_ref=event_id)
        self.validate_state(updated)
        return updated

    def stage_severe_condition(self, state, encounter, *, exposure_id, actor, target,
                               event_id, sequence, action_ref, rule_ref, context,
                               injuries=(), function=None):
        """Hand an independently adjudicated consequence through existing health receipts."""
        self.validate_state(state)
        origin = next((row for row in state["records"] if row["id"] == exposure_id), None)
        if (origin is None or origin["actor_id"] != target or origin["severity"] != "dangerous-exposure"
                or exposure_id not in context.get("verified_condition_origins", ())):
            raise ValueError("severe exposure consequence needs a verified resolved origin")
        if any(receipt.outcome == "condition" and receipt.target_id == target
               and receipt.detail and receipt.detail[0] == exposure_id for receipt in encounter.receipts):
            raise ValueError("exposure consequence already resolved for this actor")
        return stage_condition(encounter, event_id=event_id, sequence=sequence, action_ref=action_ref,
                               actor=actor, target=target, rule_ref=rule_ref, context=context,
                               origin_ref=exposure_id, injuries=injuries, function=function)


def stage_clothing_service(catalog, inventory, actor, ident, operation, outcome, *,
                           inventory_id, event_id, sequence, at, evidence, context, financial_ids=()):
    """Route a completed cloth work receipt to the existing inventory owner."""
    item = item_index(inventory.items).get(ident)
    if (not _owned(item, actor) or catalog.garment(item) is None or context.get("actor") != actor
            or not context.get("verified_work") or operation not in {"clean", "wash", "repair", "replace-material", "tailor"}):
        raise ValueError("clothing service requires verified work on an owned garment")
    if any(key not in {"condition", "integrity"} for key in outcome) or not outcome:
        raise ValueError("a clothing service may only update evidenced condition and integrity")
    if financial_ids and not set(financial_ids) <= set(context.get("verified_financial_ids", ())):
        raise ValueError("clothing service payment reference is unresolved")
    kind = "repair" if operation in {"repair", "replace-material", "tailor"} else "preserve"
    return stage(inventory, inventory_id=inventory_id, event_id=event_id, sequence=sequence, at=at,
                 changes=(Change(kind, ident, replace(item, **outcome)),), evidence=evidence,
                 context=context, financial_ids=financial_ids)


def startup_clothing(root, calendar, time, *, path=None):
    state_path = Path(path) if path is not None else root / DIRECTORY / "state.json"
    if path is None and not state_path.is_file():
        return dict(status="unestablished", documented_actors=0, configured_outfits=0)
    model = Exposure.load(root)
    state = model.restore(state_path)
    status = "restored" if any(state[key] for key in ("actors", "garments", "outfits")) else "unestablished"
    if calendar is not None and status == "restored":
        at = CampaignMoment.from_stamp(dict(year=calendar["year"], day=calendar["annual_day"], time=time))
        if any(row["last_at"] > at.absolute_minute for key in ("actors", "garments") for row in state[key].values()):
            status = "review-clock"
    return dict(status=status, documented_actors=len(state["actors"]), configured_outfits=len(state["outfits"]))


def gameplay_inputs(exposure):
    """One contextual input for existing travel or combat adjudication, with no penalty applied."""
    protection_result = exposure["protection"]
    risks = exposure["risks"]
    return dict(comfort=exposure["comfort"], mobility=protection_result["mobility"] if protection_result else None,
                dexterity_review="dexterity-review" in risks, endurance_review="endurance-review" in risks,
                rest_review="rest-review" in risks, water_review="water-requirements-review" in risks,
                outdoor_shelter_review="seek-shelter" in risks, risks=risks, uncertainty=exposure["uncertainty"])


if __name__ == "__main__":
    model = Exposure.load()
    model.restore(ROOT / DIRECTORY / "state.json")
    print("Clothing definitions, environmental settings, and state valid.")
