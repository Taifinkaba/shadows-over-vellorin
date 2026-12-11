"""Validate Worldforge schema, topology, rendering, ownership and visibility."""
from collections import Counter
from itertools import combinations
import math
import re
import sys
from xml.etree import ElementTree as ET

from jsonschema import Draft202012Validator
from shapely.geometry import shape

if __package__:
    from .worldforge import ACTIVE_EDITION, MAPS, ROOT, PROPOSAL, STATUS, approved, edition_inputs, load_atlas, player_export, read
else:
    from worldforge import ACTIVE_EDITION, MAPS, ROOT, PROPOSAL, STATUS, approved, edition_inputs, load_atlas, player_export, read


DISCOVERY={"unverified","discovered","undiscovered","partially-explored","historically-known"}
GEOMETRIES={"Point":0,"MultiPoint":1,"LineString":1,"MultiLineString":2,"Polygon":2,"MultiPolygon":3}


def require(condition,description):
    if not condition:
        raise ValueError(description)


def schema(name,row):
    Draft202012Validator(read(MAPS/f"schemas/{name}.schema.json")).validate(row)


def sources(row):
    paths=row.get("sources",[])
    require(bool(paths) and all((ROOT/path).is_file() and (ROOT/path).resolve().is_relative_to(ROOT)
            for path in paths),f"Missing or external source: {row}")


def geometry(row,meta):
    kind=row["type"]
    require(kind in GEOMETRIES,f"Unsupported geometry {kind}")
    def check(values,depth):
        if depth:
            require(isinstance(values,list) and len(values)>0,"Empty geometry member")
            for child in values:
                check(child,depth-1)
        else:
            require(len(values)==meta["dimensions"] and all(type(n) in (int,float) and math.isfinite(n)
                    and 0<=n<=bound for n,bound in zip(values,meta["bounds"],strict=True)), "Coordinate outside frame")
    coords=row["coordinates"]
    check(coords,GEOMETRIES[kind])
    polygons=([coords] if kind=="Polygon" else coords) if "Polygon" in kind else []
    for poly in polygons:
        for ring in poly:
            require(len(ring)>=4 and ring[0]==ring[-1],"Polygon ring must close")
    spatial=shape(row)
    require(spatial.is_valid and not spatial.is_empty,"Invalid spatial geometry or self-intersection")
    return spatial


def validate(edition="year860-worldforge-v1"):
    base,proposal=edition_inputs(edition)
    # Preserve the legacy import seam used by the v1 fixture tests.
    if edition.endswith("-v1"):
        base=read(MAPS/"catalog.json")
        proposal=read(PROPOSAL)
    if edition.endswith("-v1"):
        ecology = read(ROOT / "state/ecology/habitats.json")
        require(all(row["atlas_feature"] is None or row["atlas_feature"] in base["features"]
                    for row in ecology["observations"]), "Ecology observation references an unknown atlas feature")
    if edition.endswith("-v1"):
        myth = read(ROOT / "state/mythology/references.json")
        require(all(row["atlas_ref"] is None or row["atlas_ref"] in base["features"] for row in myth["sites"]),
                "Mythology site references an unknown atlas feature")
    schema("catalog",base)
    schema("geography-proposals",proposal)
    require(set(proposal["groups"])==set(base["maps"]),"Proposal map coverage differs")
    for path in (MAPS/"approvals").glob("*.json"):
        schema("approval",read(path))
    applied=approved(base,proposal)
    draft=load_atlas(True,edition=edition)
    maps,features=draft["maps"],draft["features"]
    entities={e["path"] for e in read(ROOT/"index.json")["entries"]}
    atlas=read(ROOT/base["atlasSource"])
    require(set(row["id"] for row in atlas["labels"])<=features.keys()|{row["id"] for row in draft["annotations"]},
            "Original atlas label lost")
    require(base["importCounts"]==dict(labels=len(atlas["labels"]),connections=len(atlas["connections"])),"Import counts differ")
    require(all((ROOT/"artwork/maps"/f"year860-expanded-atlas-sheet-{i}.png").is_file() for i in ("i","ii","iii","iv")),
            "Original atlas art missing")
    require(set(features).isdisjoint(draft["routes"]) and set(features).isdisjoint(draft["gateways"]),"Spatial ID collision")
    for collection in (maps,features,draft["routes"],draft["gateways"]):
        require(all(ident==row["id"] and re.fullmatch(r"[a-z0-9][a-z0-9-]*",ident)
                    for ident,row in collection.items()), "Invalid scoped ID")
    for ident,m in maps.items():
        schema("map-metadata",m)
        require(m["discoveryStatus"] in DISCOVERY,"Invalid map discovery")
        require(not m["entityRef"] or m["entityRef"] in entities,"Invalid map owner")
        require(len(m["bounds"])==m["dimensions"] and all(math.isfinite(n) for n in m["bounds"]),"Malformed frame")
        require(m["parent"] is None or m["parent"] in maps,"Missing parent map")
        require(all(i in features for i in (*m["entryIds"],*m["exitIds"])),"Unknown map entry")
        if m["scale"]:
            require(m["coordinateSystem"]=="cartesian" and math.isfinite(m["scale"]["metersPerUnit"])
                    and m["scale"]["metersPerUnit"]>0,"Invalid physical scale")
        seen={ident}
        while m["parent"] is not None:
            require(m["parent"] not in seen,"Map hierarchy cycle")
            seen.add(m["parent"])
            m=maps[m["parent"]]
    shapes={}
    for ident,f in features.items():
        schema("spatial-features",f)
        p=f["properties"]
        require(p["mapId"] is None or p["mapId"] in maps,"Unknown feature frame")
        require(p["placementStatus"] in STATUS and p["discoveryStatus"] in DISCOVERY
                and p["visibility"]=="player","Invalid feature placement, discovery or visibility")
        require(not p["entityRef"] or p["entityRef"] in entities,"Noncanonical entity link")
        require(p.get("localMapId") is None or p["localMapId"] in maps,"Invalid local map")
        require(p["placementStatus"]!="approved-design" or p.get("approvalRef"),"Unapproved persistent geometry")
        sources(p)
        if f["geometry"] is not None:
            require(p["placementStatus"]!="unknown" and p["mapId"] in maps,"Unknown placement must be null")
            shapes[ident]=geometry(f["geometry"],maps[p["mapId"]])
    territories=[(ident,shapes[ident],f["properties"]) for ident,f in features.items()
                 if ident in shapes and f["properties"]["category"]=="territory"]
    for (a,x,p),(b,y,q) in combinations(territories,2):
        if p["mapId"]==q["mapId"] and x.intersection(y).area>1e-8:
            require(b in p.get("allowedOverlap",[]) and a in q.get("allowedOverlap",[])
                    and p.get("overlapReason") and q.get("overlapReason"),f"Unintended territory overlap {a}/{b}")
    for ident,f in features.items():
        p=f["properties"]
        if p["mapId"]=="vellorin" and p["category"] in {"settlement","city","capital"} and ident in shapes:
            require(shapes["vellorin"].covers(shapes[ident]) or
                    "tiravel-island" in shapes and shapes["tiravel-island"].covers(shapes[ident]),f"{ident} is offshore")
            require(not shapes["lake-veyl"].contains(shapes[ident]),f"{ident} lies inside the lake")
    for key in ("routes","gateways"):
        for row in draft[key].values():
            schema("routes" if key=="routes" else "connections",row)
            sources(row)
            require(all(row[k] in features for k in ("origin","destination")),f"Missing endpoint for {row['id']}")
            a,b=(features[row[k]] for k in ("origin","destination"))
            require(row["visibility"]=="player" and row["status"] in {"verified","historical","proposed","locked","inaccessible"},
                    "Invalid route status or visibility")
            if key=="routes":
                require(a["properties"]["mapId"]==b["properties"]["mapId"]==row["mapId"],"Road crosses coordinate frames")
                require(set(row["modes"])<=draft["profiles"].keys(),"Unregistered transport mode")
                if row["geometry"]:
                    geometry(row["geometry"],maps[row["mapId"]])
                    ends=row["geometry"]["coordinates"]
                    require(row["geometry"]["type"]=="LineString" and ends[0]==a["geometry"]["coordinates"]
                            and ends[-1]==b["geometry"]["coordinates"],"Road endpoints do not align")
                require(row["status"]!="verified" or row["available"] and row.get("placementStatus") in {"approved-design","surveyed","historical"},
                        "Route silently verified")
    require({features[k]["properties"]["localMapId"] for k in
             ("ashvale-estate","ashvale-lodge","therons-commercial-estate")}==
             {"ashvale-estate","ashvale-lodge","therons-commercial-estate"},"Ashvale property identity merged")
    require(maps["dsi-academy"]["parent"]=="greyhaven-valley","DSI must stay in Greyhaven")
    require(maps["worldroot"]["parent"]=="realm-network","Worldroot must stay independent")
    require(all((ROOT/path).is_file() for edition in read(MAPS/"history/editions.json")["editions"]
                for path in [edition["source"],*edition.get("assets",[])]),"Historical edition asset missing")
    for row in draft["annotations"]:
        require(row["id"] not in features and row["visibility"]=="player","Annotation leaked or became a map point")
        sources(row)
    checkpoint = draft["checkpoint"]
    if checkpoint["featureId"] is not None:
        require(player_export(draft)["checkpoint"] is not None, "Mapped checkpoint unavailable")
    else:
        require(bool(checkpoint["location"]) and bool(checkpoint["date"]), "Unmapped checkpoint unavailable")
    if __package__:
        from .render_maps import suite
    else:
        from render_maps import suite
    directory=MAPS/"generated"
    if not edition.endswith("-v1"):
        if __package__:
            from .validate_worldforge_v2 import validate_v2
        else:
            from validate_worldforge_v2 import validate_v2
        validate_v2(draft,shapes)
        directory=directory/edition.rsplit("-",1)[1]
        if edition==ACTIVE_EDITION:
            if __package__:
                from .validate_worldforge_v21 import validate_v21
            else:
                from validate_worldforge_v21 import validate_v21
            validate_v21(draft)
    effective=edition==ACTIVE_EDITION and bool(applied)
    if effective:
        directory=directory/"approved"
    for name,body in suite(edition,effective=effective).items():
        path=directory/f"{name}.svg"
        require(path.read_text()==body,f"Stale generated map {name}; rerun renderer")
        tree=ET.fromstring(body)
        ids=Counter(element.get("id") for element in tree.iter() if element.get("id"))
        require(tree.get("viewBox") and all(count==1 for count in ids.values()),"Malformed SVG layers or IDs")
    return f"Worldforge OK: {len(maps)} map frames, {len(features)} features, {len(draft['routes'])} roads, {len(draft['gateways'])} gateways"


if __name__=="__main__":
    try:
        print("V1",validate())
        print("V2",validate("year860-worldforge-v2"))
        print("V2.1",validate(ACTIVE_EDITION))
    except Exception as error:
        print(f"Worldforge validation failed: {error}",file=sys.stderr)
        sys.exit(1)
