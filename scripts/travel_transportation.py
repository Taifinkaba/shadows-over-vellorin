"""Evaluate verified manifest projections in common units. Never mutate an owner."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __package__:
    from .session_confluence import owner_data
    from .spell_registry import load_catalog, quoted_costs
    from .validate import require
else:
    from session_confluence import owner_data
    from spell_registry import load_catalog, quoted_costs
    from validate import require


def quantity(value):
    require(type(value) is int and value >= 0, "unknown or invalid quantity")
    return value


def available(asset, actor, location, terrain):
    require(actor and location and terrain and asset.get("id") and asset.get("owner")
            and asset.get("custodian") and asset.get("source") and asset.get("location") == location
            and actor in asset.get("permissions", ()) and terrain in asset.get("terrain", ())
            and asset.get("fit") is True and asset.get("available") is True
            and (asset.get("rental") is False or (asset.get("terms") and asset.get("rental_valid") is True)),
            "verify title, custody, access, rental, condition and terrain")


def manifest(vehicle, animals, loads, actor, location, terrain):
    """Each load includes passenger/equipment mass. Haul allocations include tare."""
    available(vehicle, actor, location, terrain)
    require(isinstance(loads, dict) and vehicle.get("manifest_verified") is True, "unverified manifest")
    totals = {key: sum(quantity(row.get(key)) for row in loads.values()) for key in ("grams", "litres", "seats")}
    for key, amount in totals.items():
        require(amount <= quantity(vehicle.get(key)), "vehicle limit: " + key)
    gross = totals["grams"] + quantity(vehicle.get("tare"))
    require(animals and vehicle.get("harness_verified") is True and set(animals) == set(vehicle["team"]),
            "verify team and harness")
    for ident, animal in animals.items():
        require(ident == animal["id"] and quantity(animal.get("share")) <= quantity(animal.get("haul")),
                "independent hauling limit")
        available(animal, actor, location, terrain)
    require(sum(a["share"] for a in animals.values()) == gross, "unallocated mass")
    return totals


def carry(animal, actor, location, terrain, rider_lb, kit_lb):
    available(animal, actor, location, terrain)
    require(quantity(rider_lb) + quantity(kit_lb) <= quantity(animal.get("carry_lb")), "mount overloaded")


def magic(persona, method, permit, mp, *, exceptional=False, pounds=None, living=None):
    """Permit is the exact reviewed capability projection from VLMS."""
    require(persona in {"theron-ashvale", "duskiel"} and (persona != "duskiel" or exceptional is True)
            and permit.get("persona") == persona and method and permit.get("method") == method
            and permit.get("source") and permit.get("pool") and permit.get("tariff_source")
            and all(permit.get(k) is True for k in ("access", "learned", "equipment", "range",
                                                    "destination", "capacity", "environment", "authorized")),
            "unsupported magical passage")
    cost = quantity(permit.get("cost"))
    if method == "residential-anchor":
        require(cost == 120 and living is False and 0 < quantity(pounds) <= 200
                and permit.get("prepared") is True and permit.get("seconds") == 60,
                "receiving compartment limits")
    else:
        require(method in {"spatial-step", "extended-spatial-transfer", "ward-sense", "levitation",
                           "wind-flight", "sky-sovereign-flight"}, "unsupported spell")
        spell = next(row for row in load_catalog(ROOT)["definitions"] if row["spell_id"] == method)
        tariff = quoted_costs(ROOT, spell)
        require(tariff and spell["adoption_status"] == "established"
                and spell["resource_scope"] == permit["pool"], "verify spell and pool")
        if "activation_mp" in tariff:
            flight = owner_data(ROOT, "entities/mechanics/independent-magical-flight.md", "flight-certification")
            minutes = quantity(permit.get("minutes"))
            burst = quantity(permit.get("burst_seconds", 0))
            require(permit.get("atmosphere") is True and permit.get("control") is True
                    and burst <= flight["burst_max_seconds"], "unsupported flight conditions")
            expected = tariff["activation_mp"] + minutes * tariff["sustained_mp_per_minute"]
            if burst:
                expected += flight["burst_additional_mp"]
        else:
            expected = tariff["mp"]
        require(cost == expected, "tariff mismatch")
    require(cost <= quantity(mp), "insufficient mana")
    return mp - cost


def account(balances, changes, *, elapsed, used=()):
    """Preview exact signed deltas keyed by (owner, item, unit), including CP and MP."""
    remaining, seen = dict(balances), set(used)
    for row in changes:
        key, ref, delta = row["key"], row["transaction"], row["delta"]
        require(elapsed is True and ref and (ref, key) not in seen and key in remaining
                and row.get("source") and row.get("authorized_owner") == key[0]
                and type(delta) is int and delta != 0 and quantity(remaining[key]) + delta >= 0,
                "unsupported, duplicated or unaffordable movement")
        remaining[key] += delta
        seen.add((ref, key))
    return remaining, frozenset(seen)


def storage(container, actor, item, *, living, occupied, amount):
    """Single certified dimension, applied to each independently supported bound."""
    require(living is False and item and container.get("source") and container.get("version")
            and actor in container.get("permissions", ()) and container.get("accessible") is True
            and quantity(occupied) + quantity(amount) <= quantity(container.get("limit")),
            "unverified storage access or capacity")
    return occupied + amount


def lodging(site, guests):
    require(site.get("source") and site.get("owner") and site.get("permission") is True
            and site.get("available") is True and site.get("services") and 0 < quantity(guests)
            <= quantity(site.get("vacancies")), "verify lodging")
    return quantity(site.get("quoted_cp"))
