"""Export one player-safe map, its sources and scale for use in chat."""
import argparse
import json
from pathlib import Path

if __package__:
    from .worldforge import EDITIONS, MAPS, load_atlas, player_export, read
else:
    from worldforge import EDITIONS, MAPS, load_atlas, player_export, read


def map_export(data,map_id):
    meta=data["maps"][map_id]
    features=[{"id":f["id"],"geometry":f["geometry"],**{k:p[k] for k in
                ("name","category","placementStatus","existenceStatus","discoveryStatus","ownershipStatus","engineeringGroup",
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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map",dest="map_id")
    parser.add_argument("--edition",choices=EDITIONS,default="year860-worldforge-v2")
    parser.add_argument("--draft",action="store_true")
    parser.add_argument("--generate",action="store_true",help="Regenerate files for all frames in maps/exports/chat.")
    args=parser.parse_args()
    data=player_export(load_atlas(args.draft,edition=args.edition))
    if args.generate:
        target=MAPS/"exports/chat"/args.edition
        target.mkdir(parents=True,exist_ok=True)
        # The suffix keeps an approved export from overwriting the design-review edition.
        suffix="-draft" if args.draft else ""
        for ident in data["maps"]:
            (target/f"{ident}{suffix}.json").write_text(json.dumps(map_export(data,ident),ensure_ascii=False,separators=(",",":"))+"\n")
        index={key:{"name":m["name"],"parent":m["parent"],"file":f"{key}{suffix}.json"}
               for key,m in data["maps"].items()}
        (target/f"map-index{suffix}.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n")
    elif args.map_id in data["maps"]:
        print(json.dumps(map_export(data,args.map_id),ensure_ascii=False,separators=(",",":")))
    else:
        parser.error("Supply a registered --map ID or use --generate")


if __name__=="__main__":
    main()
