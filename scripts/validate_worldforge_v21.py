"""Verify metadata finalization without modifying historical geometry."""
from collections import Counter
if __package__:
    from .worldforge import ACTIVE_EDITION, ROOT, approved, edition_inputs, load_atlas, player_export
else:
    from worldforge import ACTIVE_EDITION, ROOT, approved, edition_inputs, load_atlas, player_export


def require(condition,message):
    if not condition:
        raise ValueError(message)


def validate_v21(draft):
    previous=load_atlas(True,edition="year860-worldforge-v2")
    for key in ("features","routes"):
        require(previous[key].keys()==draft[key].keys(),f"{key} changed identity coverage")
        for ident,row in draft[key].items():
            require(row["geometry"]==previous[key][ident]["geometry"],f"Geometry changed: {ident}")
    for ident,meta in draft["maps"].items():
        basis=previous["maps"][ident]
        require(all(meta[k]==basis[k] for k in ("parent","bounds","coordinateSystem","relation")),
                f"Map frame moved: {ident}")
        require((meta["scale"] or {}).get("metersPerUnit")== (basis["scale"] or {}).get("metersPerUnit"),
                f"Map frame rescaled: {ident}")
        rows=[f for f in draft["features"].values() if f["properties"]["mapId"]==ident]
        placed=sum(f["geometry"] is not None for f in rows)
        require(meta["placedFeatureCount"]==placed and meta["unplacedFeatureCount"]==len(rows)-placed and
                (meta["completenessStatus"]=="unplaced")== (placed==0),f"Map coverage mismatch: {ident}")
        if meta["parentAttachmentStatus"]=="approved-design":
            require(meta["anchor"]["ratio"]>0 and meta["geographyApprovalStatus"]=="approved-design",
                    "Attachment lacks geometry approval")
    for ident,row in draft["features"].items():
        props=row["properties"]
        if props["discoveryStatus"]!=previous["features"][ident]["properties"]["discoveryStatus"] or                 props["visitStatus"]!="unknown":
            require(bool(props["discoveryEvidence"]) and all((ROOT/r["source"]).is_file()
                    and r["qualifier"] for r in props["discoveryEvidence"]),f"Missing discovery evidence for {ident}")
        require(props["visitStatus"] in {"previously-visited","historically-visited","currently-occupied",
                                       "never-visited","known-remotely","not-applicable","unknown"},"Invalid visit status")
        require(props["discoveryStatus"] in {"unverified","undiscovered","historically-known",
                    "discovered","partially-explored"},"Invalid discovery status")
    require(draft["checkpoint"]==previous["checkpoint"] and draft["gateways"]==previous["gateways"],
            "Historical continuity or gateway verification changed")
    effective=load_atlas(edition=ACTIVE_EDITION)
    safe=player_export(effective)
    require(all(f["properties"]["placementStatus"]!="proposed" or f["geometry"] is None
                for f in safe["features"].values()),"Effective export exposes draft geometry")
    applied=approved(*edition_inputs(ACTIVE_EDITION))
    if set(applied)==set(draft["groups"]):
        for key in ("maps","features","routes","gateways","relationships","checkpoint"):
            require(draft[key]==effective[key],f"Reviewed and effective atlas differ: {key}")
        for ident,row in effective["features"].items():
            properties=row["properties"]
            prior=previous["features"][ident]["properties"]
            require(properties.get("ownershipStatus")==prior.get("ownershipStatus"),
                    f"Ownership changed: {ident}")
        require(effective["maps"]["tiravel"]["parentAttachmentStatus"]=="approved-design",
                "Approved Tiravel attachment unavailable")
    return Counter(meta["completenessStatus"] for meta in draft["maps"].values())
