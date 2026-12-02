"""Query Worldforge locations, distances, routes, and checkpoint state as JSON."""
import argparse
import json
from worldforge import ACTIVE_EDITION, EDITIONS, journey, load_atlas, locate, player_export, straight_line


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["distance","route","location","maps","checkpoint"])
    parser.add_argument("--from", dest="origin")
    parser.add_argument("--to", dest="destination")
    parser.add_argument("--planning",action="store_true",help="Allow approved physical alignments with unverified access")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--edition",choices=EDITIONS,default=ACTIVE_EDITION)
    parser.add_argument("--mode", default="walking")
    parser.add_argument("--optimize", choices=["distance","time","mana","cost"],default="distance")
    parser.add_argument("--format",choices=["json"],default="json")
    args=parser.parse_args()
    data=player_export(load_atlas(args.draft,edition=args.edition))
    try:
        if args.action=="route":
            result=journey(data,args.origin or "",args.destination or "",args.mode,args.optimize,planning=args.planning)
        elif args.action=="distance":
            result=straight_line(data,args.origin or "",args.destination or "")
        elif args.action=="location":
            ident=locate(data,args.origin or "")
            feature=data["features"][ident]
            map_id=feature["properties"]["mapId"]
            result=dict(feature=feature,map=data["maps"].get(map_id),connections=[
                row for row in [*data["routes"].values(),*data["gateways"].values()] if ident in (row["origin"],row["destination"])],
                nearby=sorted([
                    dict(id=other,meters=measured["meters"])
                    for other,f in data["features"].items()
                    if other!=ident and f["properties"]["mapId"]==map_id
                    and (measured:=straight_line(data,ident,other))["meters"] is not None],
                    key=lambda row:row["meters"])[:8])
        else:
            result=data[args.action]
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
