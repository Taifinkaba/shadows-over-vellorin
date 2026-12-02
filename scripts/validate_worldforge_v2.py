"""Reconciliation-specific geometry and evidence invariants."""
from collections import Counter
import math

from shapely.geometry import Point

if __package__:
    from .reconcile_worldforge import ACRE, ESTATE
    from .worldforge import ROOT, load_atlas, player_export, route_units
else:
    from reconcile_worldforge import ACRE, ESTATE
    from worldforge import ROOT, load_atlas, player_export, route_units


def require(condition,message):
    if not condition:
        raise ValueError(message)


def validate_v2(atlas,shapes):
    features=atlas["features"]
    meta=atlas["maps"]
    require(meta["vellorin"]["knownRegionBounds"]==[1200,850] and
            meta["vellorin"]["scale"]["metersPerUnit"]==1000,"Known region rescaled")
    require(shapes["tiravel"].equals(shapes["tiravel-island"]) and
            shapes["tiravel"].disjoint(shapes["vellorin"]),"Tiravel must be an independent island")
    require(not any(r["origin"]=="tiravel" or r["destination"]=="tiravel" for r in atlas["routes"].values()),
            "Unverified ordinary road to Tiravel")
    for loc,territory in [("caelthorne","valedorn"),("ironhollow-hold","ironhollow-holds"),("rivermere","rivermere-league")]:
        require(shapes[territory].covers(shapes[loc]),f"{loc} left its established territorial context")
    require(shapes["northern-marches"].covers(shapes["brackenford"]),"Brackenford outside the Northern Marches")
    require(shapes["bracken-river"].distance(shapes["brackenford"])<1e-8 and
            shapes["vellorin"].boundary.distance(Point(shapes["bracken-river"].coords[-1]))<1e-8,
            "Bracken River lost Brackenford or the coast")
    require(shapes["bracken-river"].distance(Point(shapes["bracken-tributary"].coords[-1]))<1e-8,
            "Bracken tributary has no confluence")
    require(shapes["briarfall-water"].distance(shapes["briarfall-crossing"])<1e-8,
            "Briarfall draft crossing has no watercourse")
    require(not shapes["estate-expansion"].intersection(shapes["commercial-estate-boundary"]).area and
            math.isclose(shapes["commercial-estate-boundary"].area,280*ACRE,rel_tol=.0001),
            "Owned parcel must cover approximately 280 acres independently of the expansion")
    for ident,f in features.items():
        p=f["properties"]
        require(p.get("existenceStatus","confirmed") in {"confirmed","historical-design","proposed","rumored","unresolved"},
                "Invalid existence status")
        if ident in shapes and p["mapId"]==ESTATE and ident!="estate-expansion":
            require(shapes["commercial-estate-boundary"].covers(shapes[ident]),f"{ident} lies outside owned estate")
    for ident,acres in [("crownway-property-owned",60),("westwind-coastal-estate-owned",120)]:
        require(math.isclose(shapes[ident].area,acres*ACRE,rel_tol=.0001),f"Incorrect {ident} area")
    trail=features["evergreen-trail"]["geometry"]
    require(trail["coordinates"][0]==trail["coordinates"][-1] and shapes["evergreen-trail"].is_simple and
            math.isclose(route_units(trail),2400,rel_tol=.01),"Evergreen Trail no longer a continuous 2.4 km loop")
    require(features["dragon-friendship-retreat"]["properties"]["parentRegion"]==ESTATE,"Retreat outside estate context")
    expected={"ashvale-grand-arena":Counter({"phase-vi-test":2,"combat-obelisk":6,"spectator-protection":24,
                "stabilization":12,"combat-containment":8}),"eternal-barrier":Counter(primary=6,secondary=12,outer=24)}
    for frame,counts in expected.items():
        actual=Counter(p["engineeringGroup"] for ident,f in features.items() if ident in shapes
            and (p:=f["properties"])["mapId"]==frame and p.get("parentRegion")==frame and p.get("engineeringGroup"))
        require(actual==counts,f"Engineering inventory differs for {frame}")
    require(all(features[i]["geometry"] is None for i in ("barrier-primary","barrier-secondary","barrier-outer")),
            "Obsolete cosmic node arrays still mapped")
    altitudes=[f["geometry"]["coordinates"][2] for ident,f in features.items()
               if ident in shapes and f["geometry"]["type"]=="Point" and f["properties"]["mapId"]=="worldroot-vertical" and ident!="vertical-upper-currents"]
    require(features["vertical-upper-currents"]["geometry"]["coordinates"][2]>max(altitudes)
            and meta["worldroot"]["scale"] is None,"Worldroot elevation or scale conflict")
    slots=[f for i,f in features.items() if i.startswith("aetherion-gateway-slot-")]
    require(len(slots)==7 and all(f["geometry"] is None and f["properties"]["destination"] is None for f in slots),
            "Grand Transit City slots must not be assigned destinations")
    for row in atlas["relationships"]:
        require(row["origin"] in features and row["destination"] in features and
                all((ROOT/src).is_file() for src in row["sources"]),"Historical relationship provenance missing")
    require("sevenfold-haven" not in meta and "unmaking-presence" not in features,"Unresolved interiors or threats became geometry")
    safe=player_export(atlas)
    require(all(f["properties"]["visibility"]=="player" for f in safe["features"].values()),"Private features escaped")
    approved=load_atlas(edition=atlas["proposalId"])
    require(approved["checkpoint"]==atlas["checkpoint"],"Edition changed campaign checkpoint")
