"""Read-only Cartesian atlas, visibility filtering, and deterministic routing."""
import hashlib
import heapq
import json
import math
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "maps"
PROPOSAL = MAPS / "proposals/year860-worldforge-v1.json"
V2 = MAPS / "proposals/year860-worldforge-v2.json"
V21 = MAPS / "proposals/year860-worldforge-v2.1.json"
ACTIVE_EDITION = "year860-worldforge-v2.1"
EDITIONS = {"year860-worldforge-v1": PROPOSAL, "year860-worldforge-v2": V2, ACTIVE_EDITION: V21}
MILE_METERS = 1609.344
STATUS = {"historical","proposed","approved-design","surveyed","approximate","unknown"}


def read(path):
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:
                raise ValueError(f"Duplicate JSON key: {key}")
            value[key]=item
        return value
    def nonfinite(token):
        raise ValueError(f"Non-finite JSON token: {token}")
    return json.loads(Path(path).read_text(),object_pairs_hook=unique,parse_constant=nonfinite)


def revision(path=PROPOSAL):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def distance(a,b):
    if len(a)!=len(b) or len(a) not in (2,3) or any(not math.isfinite(n) for n in (*a,*b)):
        raise ValueError("Coordinates must be finite and share a two- or three-dimensional frame")
    return math.dist(a,b)


def route_units(geometry):
    points=geometry["coordinates"]
    return sum(distance(a,b) for a,b in zip(points,points[1:]))


def leaflet(xy, height):
    return [height-xy[1], xy[0]]


def transform(xy,anchor):
    if not anchor or not anchor.get("ratio"):
        raise ValueError("The nested map has no calibrated parent transformation")
    return [p+(v-l)*anchor["ratio"] for v,l,p in zip(xy,anchor["localPoint"],anchor["parentPoint"],strict=True)]


def approval_groups():
    assignments={
        "mortal":("vellorin",), "regional":("valedorn","greyhaven-valley","dsi-academy"),
        "holdings":("holdings","ashvale-estate","ashvale-lodge","therons-commercial-estate"),
        "worldroot":("worldroot","worldroot-vertical"),
        "realms":("realm-network","aetherion","elaris","verdant-refuge","ivory-expanse"),
        "celestial":("celestial-frontier",),
    }
    return assignments


def group_parts(map_id, group, catalog):
    """Select independent approval groups, including the five splits of the mortal map."""
    if map_id != "vellorin":
        return group
    selectors={
        "landmass":{"land"},
        "borders":{"territory","administrative","unresolved"},
        "settlements":None,
        "terrain":{"water","river","elevation","forest","terrain"},
        "transport":{"route"},
    }
    buckets={name:{"geometry":{},"scale":None} for name in selectors}
    buckets["landmass"]["scale"]=group["scale"]
    for ident,geometry in group["geometry"].items():
        category="route" if ident in catalog["routes"] else catalog["features"][ident]["properties"]["category"]
        name=next((name for name,categories in selectors.items() if categories and category in categories),"settlements")
        buckets[name]["geometry"][ident]=geometry
    return buckets


def proposal_groups(catalog, draft):
    output={}
    for name,ids in approval_groups().items():
        if name=="mortal":
            output.update({key:{"vellorin":part} for key,part in group_parts("vellorin",draft["groups"]["vellorin"],catalog).items()})
        else:
            members=(*ids,*(mid for mid,m in catalog["maps"].items() if mid not in ids and mid!="vellorin"
                             and m.get("approvalGroup")==name))
            output[name]={mid:draft["groups"][mid] for mid in members}
    return output


def approved(catalog, proposal):
    result={}
    groups=proposal_groups(catalog,proposal)
    for path in sorted((MAPS/"approvals").glob("*.json")):
        record=read(path)
        if record["proposalId"] not in EDITIONS:
            raise ValueError(f"Unknown approval edition: {path.name}")
        if record["proposalId"]!=proposal["id"]:
            continue
        if (record["status"]!="approved"
                or record["revision"]!=revision(EDITIONS[proposal["id"]]) or not record["approvalRef"].strip()
                or set(record["checkpoint"])!={"date","time","location","status"}):
            raise ValueError(f"Invalid or stale approval: {path.name}")
        for name in record["groups"]:
            if name in result or name not in groups:
                raise ValueError(f"Unknown or duplicated approval group: {name}")
            result[name]=record["approvalRef"]
    check_dependencies(proposal,result)
    return result


def check_dependencies(proposal, groups):
    for group,deps in proposal.get("dependencies",{}).items():
        if group in groups and (missing:=set(deps)-set(groups)):
            raise ValueError(f"{group} requires approval of {', '.join(sorted(missing))}")


def edition_inputs(edition):
    if edition not in EDITIONS:
        raise ValueError(f"Unknown map edition: {edition}")
    proposal=read(EDITIONS[edition])
    if edition==ACTIVE_EDITION:
        dependencies={
            "maps/catalog.json", "maps/proposals/year860-worldforge-v2.json",
            "scripts/worldforge.py", "scripts/approve_geography.py",
            "maps/schemas/approval.schema.json",
        }
        if set(proposal.get("inputs",{}))!=dependencies or any(
            revision(ROOT/path)!=checksum for path,checksum in proposal["inputs"].items()
        ):
            raise ValueError("V2.1 approval inputs changed; create a new reviewed revision")
        data,parent=edition_inputs("year860-worldforge-v2")
        proposal={**parent,**proposal,"groups":parent["groups"]}
        for ident,meta in proposal["mapMetadata"].items():
            data["maps"][ident].update(meta)
        for ident,props in proposal["historicalMetadata"].items():
            data["features"][ident]["properties"].update(props)
    else:
        data=read(MAPS/"catalog.json")
        for key,rows in proposal.get("updates",{}).items():
            data[key].update(rows)
        for route in proposal.get("retiredRoutes",[]):
            del data["routes"][route]
    return data,proposal


def attachment_status(meta, approvals, draft):
    attachment=meta.get("parentAttachment")
    if not attachment:
        return "unmeasured" if meta["parent"] else "not-applicable"
    if set(attachment["requires"])<=set(approvals):
        return "approved-design"
    return "proposed" if draft else "unapproved"


def load_atlas(draft=False, *, private_catalog=None, edition="year860-worldforge-v1"):
    data,proposal=edition_inputs(edition)
    data["relationships"]=proposal.get("relationships",[])
    data["dependencies"]=proposal.get("dependencies",{})
    groups=proposal_groups(data,proposal)
    approvals=approved(data,proposal)
    for name,entries in groups.items():
        if not draft and name not in approvals:
            continue
        status="approved-design" if name in approvals else "proposed"
        for map_id,entry in entries.items():
            if entry["scale"]:
                data["maps"][map_id]["scale"]=dict(metersPerUnit=entry["scale"],status=status,approvalRef=approvals.get(name))
            for ident,geometry in entry["geometry"].items():
                item=data["features"].get(ident) or data["routes"][ident]
                props=item.get("properties", item)
                if item["geometry"] is not None and props.get("placementStatus") in {"historical","surveyed","approved-design"}:
                    raise ValueError(f"Proposal may not overwrite established placement: {ident}")
                item["geometry"]=geometry
                props.update(placementStatus=status,proposalGroup=name,approvalRef=approvals.get(name))
    if edition==ACTIVE_EDITION:
        group_for_map={mid:name for name,members in groups.items() for mid in members if mid!="vellorin"}
        for mid,meta in data["maps"].items():
            relevant={group_for_map[mid]} if mid in group_for_map else {"landmass","borders","terrain","settlements","transport"}
            effective=sorted(relevant&approvals.keys())
            meta["geographyApprovalStatus"]=(
                "approved-design" if set(effective)==relevant else "partially-approved" if effective else "pending")
            meta["physicalScaleStatus"]=meta["scale"]["status"] if meta["scale"] else (
                "unmeasured" if meta["coordinateSystem"]=="cartesian" else "not-applicable")
            meta["parentAttachmentStatus"]=attachment_status(meta,approvals,draft)
            attachment=meta.pop("parentAttachment",None)
            if attachment and meta["parentAttachmentStatus"]=="approved-design":
                meta["anchor"]=attachment["transform"]
            elif attachment and draft:
                meta["proposedAnchor"]=attachment["transform"]
        data["approvalScopes"]=proposal["approvalScopes"]
        for feature in data["features"].values():
            props=feature["properties"]
            props.setdefault("visitStatus","unknown")
            props.setdefault("explorationStatus","unverified")
            props.setdefault("existenceStatus","unresolved" if props.get("atlasStatus")=="unverified" else "confirmed")
    if private_catalog:
        if Path(private_catalog).resolve().is_relative_to(ROOT):
            raise ValueError("Private overlays must be outside the public checkout")
        overlay=read(private_catalog)
        for key in ("maps","features","routes","gateways"):
            for ident,row in overlay.get(key,{}).items():
                if ident in data[key] or row.get("properties",row).get("visibility")!="gm":
                    raise ValueError("Private overlay must use separate GM-only IDs")
                data[key][ident]=row
        data["annotations"].extend(overlay.get("annotations",[]))
    checkpoint=read(ROOT/"state/checkpoint.json")
    current=next((ident for ident,f in data["features"].items()
                  if checkpoint["location"].split(",")[0].strip()==f["properties"]["name"]),None)
    if edition==ACTIVE_EDITION:
        for ident,feature in data["features"].items():
            props=feature["properties"]
            if props["visitStatus"]=="currently-occupied" and ident!=current:
                props["visitStatus"]="historically-visited"
    data.update(checkpoint={**{key:checkpoint[key] for key in ("date","time","location","status")},"featureId":current},
                revision=revision(EDITIONS[edition]),proposalId=proposal["id"],groups=list(groups),
                groupMaps={name:list(entries) for name,entries in groups.items()},draft=draft)
    return data


def player_export(data):
    clean=deepcopy(data)
    for key in ("maps","features","routes","gateways"):
        clean[key]={ident:row for ident,row in clean[key].items()
                    if row.get("properties",row).get("visibility")=="player"
                    and row.get("properties",row).get("discoveryStatus")!="undiscovered"}
    clean["features"]={i:f for i,f in clean["features"].items()
                       if f["properties"]["mapId"] is None or f["properties"]["mapId"] in clean["maps"]}
    for key in ("routes","gateways"):
        clean[key]={i:r for i,r in clean[key].items() if r["origin"] in clean["features"]
                    and r["destination"] in clean["features"] and (key=="gateways" or r["mapId"] in clean["maps"])}
    for row in clean["maps"].values():
        if row["parent"] not in clean["maps"]:
            row["parent"]=None
            for key in ("anchor","proposedAnchor"):
                row.pop(key,None)
        for key in ("entryIds","exitIds"):
            row[key]=[i for i in row[key] if i in clean["features"]]
    for row in clean["features"].values():
        p=row["properties"]
        for key in ("relatedFeature","parentRegion"):
            if p.get(key) not in clean["features"]:
                p.pop(key,None)
        if p.get("localMapId") not in clean["maps"]:
            p.pop("localMapId",None)
    clean["groupMaps"]={group:[map_id for map_id in ids if map_id in clean["maps"]]
                        for group,ids in clean["groupMaps"].items()}
    clean["relationships"]=[row for row in clean.get("relationships",[]) if row.get("visibility","player")=="player" and row.get("discoveryStatus")!="undiscovered"
                             and row["origin"] in clean["features"] and row["destination"] in clean["features"]]
    if data.get("proposalId")==ACTIVE_EDITION:
        protected_sources=set()
        restricted_ids=set()
        for key in ("maps","features","routes","gateways"):
            for ident,row in data[key].items():
                if ident not in clean[key] or key=="gateways" and row["status"]=="restricted":
                    restricted_ids.add(ident)
                    props=row.get("properties",row)
                    protected_sources.update(p for p in [props.get("entityRef"),*props.get("sources",[])] if p)
        # Exclude reference paths associated with hidden records, even if a public
        # row repeats the same path or includes it in a nested evidence entry.
        def public_source(path):
            return (isinstance(path,str) and not path.startswith("/")
                    and (ROOT/path).resolve().is_relative_to(ROOT)
                    and (ROOT/path).is_file() and path not in protected_sources)
        for listing in [*map(dict.values,(clean[key] for key in ("maps","features","routes","gateways"))),clean["relationships"]]:
            for row in listing:
                props=row.get("properties",row)
                for key in ("gmNotes","privateNotes","restrictedSources","privateDescription"):
                    props.pop(key,None)
                if "sources" in props:
                    props["sources"]=[p for p in props["sources"] if public_source(p)]
                if props.get("entityRef") and not public_source(props["entityRef"]):
                    props["entityRef"]=None
                if "discoveryEvidence" in props:
                    props["discoveryEvidence"]=[r for r in props["discoveryEvidence"] if public_source(r["source"])]
        clean["gateways"]={i:r for i,r in clean["gateways"].items() if r["status"]!="restricted"}
        def scrub(value):
            if isinstance(value,dict):
                if value.get("visibility") in {"gm","restricted"} or (
                    isinstance(value.get("source_ref"),str) and not public_source(value["source_ref"])):
                    return None
                return {key:cleaned for key,item in value.items() if not key.startswith(("private","gmNotes","restrictedSources"))
                        and ((cleaned:=scrub(item)) is not None or item is None)}
            if isinstance(value,list):
                return [cleaned for item in value if (cleaned:=scrub(item)) is not None or item is None]
            if isinstance(value,str) and any(token in value for token in restricted_ids|protected_sources):
                return None
            return value
        clean=scrub(clean)
    clean["annotations"]=[a for a in clean["annotations"] if a["visibility"]=="player"
                          and a["mapId"] in clean["maps"]]
    if clean["checkpoint"]["featureId"] not in clean["features"]:
        clean["checkpoint"]=None
    return clean


def locate(data, query):
    key=query.casefold().strip()
    if key in data["features"]:
        return key
    matches=[i for i,f in data["features"].items() if key in {
        name.casefold() for name in [f["properties"]["name"],*f["properties"].get("aliases",[])]}]
    if len(matches)!=1:
        raise ValueError(f"Unknown or ambiguous location: {query}")
    return matches[0]


def physical_scale(data,map_id):
    meta=data["maps"].get(map_id,{})
    scale=meta.get("scale")
    if scale and meta["coordinateSystem"]=="cartesian" and (
            scale["status"] in {"approved-design","surveyed"} or data["draft"]):
        return scale["metersPerUnit"]
    return None


def straight_line(data,origin,destination):
    a,b=(data["features"][locate(data,key)] for key in (origin,destination))
    map_id=a["properties"]["mapId"]
    scale=physical_scale(data,map_id)
    if (map_id!=b["properties"]["mapId"] or not scale or any(
            not f["geometry"] or f["geometry"]["type"]!="Point" for f in (a,b))):
        return {"meters":None,"miles":None,"reason":"Requires two placed points in the same calibrated physical frame."}
    meters=distance(a["geometry"]["coordinates"],b["geometry"]["coordinates"])*scale
    return {"meters":meters,"miles":meters/MILE_METERS,"mapId":map_id,"draft":data["draft"]}


def journey(data, origin,destination,mode="walking",optimize="distance",conditions=None,*,planning=False):
    """Plan without moving a character. Unknown weights are never treated as zero."""
    if optimize not in {"distance","time","mana","cost"} or mode not in data["profiles"]:
        raise ValueError("Unknown optimization or transportation profile")
    conditions=conditions or {}
    factor=conditions.get("weather",1)*conditions.get("load",1)
    daily=conditions.get("hoursPerDay",8)
    overhead=conditions.get("preparationSeconds",0)+conditions.get("cooldownSeconds",0)
    if not (math.isfinite(factor) and factor>0 and 0<daily<=24 and math.isfinite(overhead) and overhead>=0):
        raise ValueError("Invalid travel conditions")
    a,b=locate(data,origin),locate(data,destination)
    profile=data["profiles"][mode]
    eligible=mode in {"walking","gateway"} or mode in conditions.get("availableModes",[]) or data["draft"] or planning
    speed=profile["speedKph"] or (profile.get("draftSpeedKph") if data["draft"] else None)
    graph={}
    for row in [*data["routes"].values(),*data["gateways"].values()]:
        physical="mapId" in row
        if physical:
            if (not eligible or mode not in row["modes"] or not row["geometry"] or row["status"] in {"locked","inaccessible"}
                or (not data["draft"] and (not row["available"] or row["status"]!="verified")
                    and not (planning and row.get("placementStatus") in {"approved-design","surveyed","historical"}))):
                continue
            scale=physical_scale(data,row["mapId"])
            meters=route_units(row["geometry"])*scale if scale else None
            seconds=meters*3.6/speed*row["terrainMultiplier"]*factor if meters is not None and speed else None
        else:
            if row["status"]!="verified" or not row["available"]:
                continue
            meters,seconds=row["distanceMeters"],row["seconds"]
        estimates=dict(distance=meters,time=seconds,mana=row["mana"],cost=row["cost"])
        leg={**row,"meters":meters,"seconds":seconds,"transition":not physical,
             "scaleStatus":data["maps"][row["mapId"]].get("physicalScaleStatus",
                   (data["maps"][row["mapId"]]["scale"] or {}).get("status","unmeasured")) if physical else "not-applicable",
             "operationalStatus":row["status"],"accessVerified":row["available"] and row["status"]=="verified"}
        for start,end in [(row["origin"],row["destination"])]+(
            [(row["destination"],row["origin"])] if row["bidirectional"] else []):
            graph.setdefault(start,[]).append((end,estimates[optimize],{**leg,"from":start,"to":end}))
    def search(allow_unknown):
        queue=[(0,0,(),a,[])]
        seen=set()
        while queue:
            unknown,weight,tie,node,path=heapq.heappop(queue)
            if node in seen:
                continue
            seen.add(node)
            if node==b:
                return path
            for end,value,leg in graph.get(node,[]):
                if end not in seen and (allow_unknown or value is not None):
                    heapq.heappush(queue,(unknown+(value is None),weight+(value or 0),
                                          (*tie,leg["id"],end),end,[*path,leg]))
        return None
    legs=search(False)
    if legs is None:
        legs=search(True)
    context=dict(origin=a,destination=b,revision=data["revision"],edition=data["proposalId"],
                 mode=mode,draft=data["draft"],planningOnly=planning or data["draft"],
                 assumptions=dict(speedKph=speed,speedStatus="proposed" if speed and not profile["speedKph"] else
                                  "established" if speed else "unknown",hoursPerDay=daily,weatherLoadMultiplier=factor,
                                  preparationSeconds=conditions.get("preparationSeconds",0),
                                  cooldownSeconds=conditions.get("cooldownSeconds",0)))
    if legs is None:
        return dict(context,status="unavailable",legs=[],routeIds=[],reason="No eligible route in this edition and mode.")
    def total(key):
        return None if any(row[key] is None for row in legs) else sum(row[key] for row in legs)
    seconds=total("seconds")
    elapsed=None if seconds is None else seconds+overhead+max(0,math.ceil(seconds/(daily*3600))-1)*(24-daily)*3600
    incomplete=any(not leg["accessVerified"] for leg in legs) or any(value is None for value in (total("meters"),seconds,total("mana"),total("cost")))
    return dict(context,status="incomplete" if incomplete else "estimated",
                optimization=optimize,legs=legs,routeIds=[leg["id"] for leg in legs],
                meters=total("meters"),physicalMeters=sum(leg["meters"] for leg in legs if not leg["transition"])
                if all(leg["meters"] is not None for leg in legs if not leg["transition"]) and any(not leg["transition"] for leg in legs) else None,
                movementSeconds=seconds,restSeconds=None if seconds is None else elapsed-seconds-overhead,seconds=elapsed,
                mana=total("mana"),cost=total("cost"),requirements=sorted({req for leg in legs for req in leg["requirements"]}),
                note="Check actual access, conditions, transport and resources. No campaign action is executed.")
