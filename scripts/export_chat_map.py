"""Export one player-safe map, its sources and scale for use in chat."""
import argparse
import json
from pathlib import Path

if __package__:
    from .worldforge import ACTIVE_EDITION, EDITIONS, MAPS, approved, edition_inputs, load_atlas, player_export, read
else:
    from worldforge import ACTIVE_EDITION, EDITIONS, MAPS, approved, edition_inputs, load_atlas, player_export, read


VIEWS={
    "vellorin-political":("vellorin",{"land","territory","administrative","unresolved","capital","city","settlement"}),
    "vellorin-physical":("vellorin",{"land","terrain","elevation","forest","river","water","lake","mountain"}),
    "vellorin-transport":("vellorin",{"land","river","water","city","settlement","capital","property"}),
    "estate-ownership":("therons-commercial-estate",{"owned","expansion","property"}),
    "evergreen-trail":("therons-commercial-estate",{"owned","terrain","trail","property","river"}),
}


def map_export(data,map_id):
    meta=data["maps"][map_id]
    features=[{"id":f["id"],"geometry":f["geometry"],**{k:p[k] for k in
                ("name","category","placementStatus","existenceStatus","discoveryStatus","ownershipStatus","engineeringGroup",
                 *(("visitStatus","explorationStatus","discoveryEvidence") if data["proposalId"]==ACTIVE_EDITION else ()) ,
                 "parentRegion","localMapId","entityRef","sources","note","establishedAcres") if k in p}}
              for f in data["features"].values() if (p:=f["properties"])["mapId"]==map_id]
    ids={map_id,*[f["id"] for f in features]}
    routes=[r for r in data["routes"].values() if r["mapId"]==map_id]
    connections=[r for r in [*data["gateways"].values(),*data.get("relationships",[])]
                 if {r["origin"],r["destination"]}&ids]
    annotations=[a for a in data["annotations"] if a["mapId"]==map_id]
    marker=data["checkpoint"] if data["checkpoint"] and data["checkpoint"]["featureId"] in ids else None
    related=sorted(({meta["parent"]}|{m["id"] for m in data["maps"].values() if m["parent"]==map_id}
                    |{f.get("localMapId") for f in features})-{None,map_id})
    return dict(map=meta,edition=data["proposalId"],revision=data["revision"],draft=data["draft"],
                features=features,routes=routes,connections=connections,annotations=annotations,
                checkpoint=marker,relatedMaps=related,legend=read(MAPS/"legend.json"))


def export_view(data,ident):
    if ident not in VIEWS:
        return map_export(data,ident)
    map_id,categories=VIEWS[ident]
    view=map_export(data,map_id)
    view["viewId"]=ident
    view["features"]=[f for f in view["features"] if f["category"] in categories
                      or view["checkpoint"] and f["id"]==view["checkpoint"]["featureId"]]
    if ident!="vellorin-transport":
        view["routes"]=[]
    return view


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map",dest="map_id")
    parser.add_argument("--edition",choices=EDITIONS,default=ACTIVE_EDITION)
    parser.add_argument("--draft",action="store_true")
    parser.add_argument("--cartography",action="store_true",help="Include Living Atlas presentation for the approved edition")
    parser.add_argument("--theme",help="Override the automatic cartographic theme")
    parser.add_argument("--width",type=int,default=1024,help="Cartographic layout width in pixels")
    parser.add_argument("--generate",action="store_true",help="Regenerate files for all frames in maps/exports/chat.")
    args=parser.parse_args()
    if args.cartography:
        if args.draft or args.edition!=ACTIVE_EDITION or args.generate or not 320<=args.width<=1920:
            parser.error("Cartography requires an effective V2.1 frame and a width from 320 to 1920")
        if __package__:
            from .cartography import atlas, chat_presentation
        else:
            from cartography import atlas, chat_presentation
        data=atlas()
        if args.map_id not in data["maps"] and args.map_id!="ashvale-inset":
            parser.error("Supply a registered frame ID or ashvale-inset")
        try:
            export=chat_presentation(data,args.map_id,args.theme,args.width)
        except KeyError:
            parser.error("Unknown cartographic theme")
        base=export_view(data,export["mapId"])
        base["presentation"]=export
        print(json.dumps(base,ensure_ascii=False,separators=(",",":")))
        return
    applied=args.edition==ACTIVE_EDITION and bool(approved(*edition_inputs(args.edition)))
    if args.draft and applied:
        if args.generate:
            parser.error("The reviewed draft exports are archived. Generate the effective edition without --draft.")
        if args.map_id:
            target=MAPS/"exports/chat"/args.edition
            entry=read(target/"map-index-draft.json").get(args.map_id)
            if entry:
                print((target/entry["file"]).read_text(),end="")
                return
        parser.error("Supply a registered --map ID")
    data=player_export(load_atlas(args.draft,edition=args.edition))
    if args.generate:
        target=MAPS/"exports/chat"/args.edition
        target.mkdir(parents=True,exist_ok=True)
        # The suffix keeps an approved export from overwriting the design-review edition.
        suffix="-draft" if args.draft else ""
        views=VIEWS if args.edition==ACTIVE_EDITION else {}
        for ident in [*data["maps"],*views]:
            (target/f"{ident}{suffix}.json").write_text(json.dumps(export_view(data,ident),ensure_ascii=False,separators=(",",":"))+"\n")
        index={key:{"name":m["name"],"parent":m["parent"],"file":f"{key}{suffix}.json"}
               for key,m in data["maps"].items()}
        index.update({key:{"name":key.replace("-"," ").title(),"parent":mid,"file":f"{key}{suffix}.json"}
                      for key,(mid,_) in views.items()})
        if applied:
            for item in index.values():
                item.update(mode="effective", revision=data["revision"])
        (target/f"map-index{suffix}.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n")
    elif args.map_id in data["maps"] or args.map_id in VIEWS and args.edition==ACTIVE_EDITION:
        print(json.dumps(export_view(data,args.map_id),ensure_ascii=False,separators=(",",":")))
    else:
        parser.error("Supply a registered --map ID or use --generate")


if __name__=="__main__":
    main()
