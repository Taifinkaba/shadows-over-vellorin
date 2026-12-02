"""Emit review derivatives for the immutable V2.1 proposal."""
from collections import Counter
import json
from worldforge import ACTIVE_EDITION, MAPS, load_atlas, read, route_units


def write(path, data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


def build():
    previous=load_atlas(True,edition="year860-worldforge-v2")
    current=load_atlas(True,edition=ACTIVE_EDITION)
    reports=MAPS/"reports"
    reports.mkdir(exist_ok=True)
    prefix=ACTIVE_EDITION
    def discovery(data):
        return dict(Counter(row["properties"]["discoveryStatus"] for row in data["features"].values()))
    entries=[]
    for ident,f in sorted(current["features"].items()):
        prior=previous["features"][ident]["properties"]
        p=f["properties"]
        record=p.get("discoveryEvidence",[])
        classification=("non-applicable" if p["visitStatus"]=="not-applicable" else
                        "historical-design" if p["existenceStatus"]=="historical-design" else
                        "corrected-historical-metadata" if record and (prior["discoveryStatus"]!=p["discoveryStatus"]
                            or p["visitStatus"]!="unknown") else
                        "proposed-design" if p["existenceStatus"]=="proposed" else "retained-uncertainty")
        entries.append(dict(featureId=ident,previousDiscoveryStatus=prior["discoveryStatus"],
            revisedDiscoveryStatus=p["discoveryStatus"],existenceStatus=p["existenceStatus"],visitStatus=p["visitStatus"],
            explorationStatus=p["explorationStatus"],placementStatus=p["placementStatus"],visibility=p["visibility"],
            evidence=record or [{"source":path,"qualifier":"Existing registration. Independent evidence of discovery or a visit remains limited."}
                                for path in p["sources"]],classification=classification,
            campaignTimeAdvanced=False,newDiscoveryAwarded=False))
    write(MAPS/"proposals"/f"{prefix}-discovery-reconciliation.json",dict(revision=current["revision"],
        before=discovery(previous),after=discovery(current),entries=entries))
    rows=[]
    for ident,meta in sorted(current["maps"].items()):
        members=[f["properties"] for f in current["features"].values() if f["properties"]["mapId"]==ident]
        scope=next(key for key,frames in reversed(list(current["groupMaps"].items())) if ident in frames)
        rows.append(dict(id=ident,name=meta["name"],parent=meta["parent"],relationship=meta["relationshipType"],
            coordinateSystem=meta["coordinateSystem"],physicalScaleStatus=meta["physicalScaleStatus"],
            parentAttachmentStatus=meta["parentAttachmentStatus"],completenessStatus=meta["completenessStatus"],
            placedFeatureCount=meta["placedFeatureCount"],unplacedFeatureCount=meta["unplacedFeatureCount"],
            knownHistoricalFacilities=[p["name"] for p in members if p.get("discoveryEvidence") and p["visitStatus"]!="not-applicable"
                                      and p["existenceStatus"]=="confirmed"],
            limitations=meta["coverageDescription"],readiness=current["approvalScopes"][scope]["recommendation"],
            recommendedExpansion="Review or survey remaining local geometry only when campaign evidence or explicit design authorizes it."))
    write(reports/f"{prefix}-map-coverage.json",dict(revision=current["revision"],
         distribution=dict(Counter(row["completenessStatus"] for row in rows)),maps=rows))
    diff={}
    for key in ("features","routes"):
        a,b=previous[key],current[key]
        diff[key]=dict(unchanged=sorted(i for i in a.keys()&b.keys() if a[i]["geometry"]==b[i]["geometry"]),
            added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),
            modified=sorted(i for i in a.keys()&b.keys() if a[i]["geometry"]!=b[i]["geometry"]))
    diff.update(unchangedScales=sorted(i for i in current["maps"] if current["maps"][i]["scale"]==previous["maps"][i]["scale"]),
        modifiedScales=[],changedParentRelationships=[dict(mapId=i,parent=m["parent"],prior=m["relation"],scope=m["relationshipType"],
            attachment=m["parentAttachmentStatus"]) for i,m in current["maps"].items()],
        changedDiscoveryMetadata=[r["featureId"] for r in entries if r["classification"] in {"corrected-historical-metadata","non-applicable"}],
        approvalDependencies=current["dependencies"],newAttachmentDependencies={"tiravel":["landmass","regional"]},
        completeness={r["id"]:r["completenessStatus"] for r in rows})
    write(reports/f"{prefix}-geometry-diff.json",dict(revision=current["revision"],previous=previous["revision"],**diff))
    travel=read(MAPS/"proposals/year860-worldforge-v2-reconciliation.json")
    comparisons=[]
    for row in travel["routeComparison"]:
        r=current["routes"][row["id"]]
        km=route_units(r["geometry"])*current["maps"][r["mapId"]]["scale"]["metersPerUnit"]/1000 if r["geometry"] else None
        comparisons.append(dict(id=r["id"],origin=r["origin"],destination=r["destination"],direction="bidirectional" if r["bidirectional"] else "forward",
            verification=r["status"],available=r["available"],sources=r["sources"],historicalEvidence=r["evidence"],
            v2Kilometers=row["v2Kilometers"],v21Kilometers=km,
            exampleWalkingHours=km/4 if km is not None and "walking" in r["modes"] else None,
            exampleWagonHours=km/4.5 if km is not None and "wagon" in r["modes"] else None,
            exampleWagonMovementDays=km/36 if km is not None and "wagon" in r["modes"] else None))
    write(reports/f"{prefix}-travel.json",dict(revision=current["revision"],comparison=comparisons,
        assumptions=dict(walkingKph=4,wagonKph=4.5,wagonMovingHoursPerDay=8),
        westbridgeItinerary=travel["westbridgeItinerary"],historicalEvidence=travel["archivalRouteEvidence"]))


if __name__=="__main__":
    build()
