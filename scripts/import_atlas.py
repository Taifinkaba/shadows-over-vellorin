"""Transcribe the Year 860 atlas and authored initial spatial proposal."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "maps"
ATLAS = "artwork/maps/year860-expanded-atlas-label-registry.json"
ERA = {"year": 860, "day": 365}
CHRONICLE = "changes/chronicles/year860-day365-eternal-legacy.md"


def read(path):
    return json.loads((ROOT / path).read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def point(xy):
    return dict(type="Point", coordinates=xy)


def polygon(*xy):
    return dict(type="Polygon", coordinates=[[ *xy, xy[0] ]])


def line(*xy):
    return dict(type="LineString", coordinates=xy)


def build():
    atlas = read(ATLAS)
    index = {entry["id"]: entry for entry in read("index.json")["entries"]}
    maps, features, proposals, routes, gateways = {}, {}, {}, {}, {}
    def register(ident, name, bounds, unit=None, parent=None, relation="context", dimensions=2):
        maps[ident] = dict(id=ident,name=name,bounds=bounds, dimensions=dimensions,
            projection="xz" if dimensions==3 else "xy",
            coordinateSystem="cartesian" if unit is not None else "schematic",
            origin="top-left", axes=["east","south"]+(["up"] if dimensions==3 else []),
            scale=None, parent=parent, relation=relation, era=ERA,
            entryIds=[], exitIds=[], visibility="player",
            entityRef=index.get(ident,{}).get("path"), discoveryStatus="unverified")
        proposals[ident] = dict(scale=unit,geometry={})
    for args in [
        ("vellorin","Vellorin",[1200,850],1000),
        ("holdings","Sovereign Holdings",[1000,650]),
        ("realm-network","Realm Network",[1050,650]),
        ("celestial-frontier","Celestial Frontier",[1150,740]),
        ("valedorn","Valedorn",[600,450],None,"vellorin","containment"),
        ("greyhaven-valley","Greyhaven Valley",[1600,1000],1,"vellorin","containment"),
        ("dsi-academy","DSI Academy",[360,240],1,"greyhaven-valley","containment"),
        ("ashvale-estate","Ashvale Family Estate",[900,650],None,"holdings"),
        ("ashvale-lodge","Ashvale Lodge",[730,500],1,"holdings"),
        ("therons-commercial-estate","Theron’s Commercial Estate",[2200,1600],1,"holdings"),
        ("worldroot","Worldroot Overview",[1060,700],None,"realm-network"),
        ("worldroot-vertical","Worldroot Vertical Atlas",[1060,700,900],None,"worldroot","context",3),
        ("aetherion","Aetherion",[1000,650],None,"realm-network"),
        ("elaris","Elaris",[850,600],None,"realm-network"),
        ("verdant-refuge","Verdant Refuge",[850,600],None,"realm-network"),
        ("ivory-expanse","Ivory Expanse",[850,600],None,"realm-network"),
    ]:
        register(*args)
    estate="therons-commercial-estate"
    realm="realm-network"
    celestial="celestial-frontier"
    map_for = {}
    for loc in atlas["labels"]:
        ident=loc["id"]
        default={"I":"vellorin","II":"holdings","III":realm,"IV":celestial}[loc["sheet"]]
        if loc["group"]=="Commercial Estate inset":
            default=estate
        if loc["group"]=="Worldroot" and ident!="worldroot":
            default="worldroot"
        map_for[ident]=default
    # Keep the road endpoints in the mortal frame and link their local maps.
    for ident in ("ashvale-estate","ashvale-lodge","briarstone-cottage","therons-commercial-estate"):
        map_for[ident]="vellorin"
    map_for.update({"dsi-in-greyhaven":"dsi-academy","aetherion-grand-transit-city":"aetherion",
        "aetherion-institute":"aetherion","elarian-enclave":"elaris"})
    def feature(ident,name,map_id,category,sources,xy=None,**fields):
        features[ident]=dict(type="Feature",id=ident,geometry=None,properties=dict(
            name=name,category=category,mapId=map_id,entityRef=index.get(ident,{}).get("path"),
            placementStatus="unknown",discoveryStatus="unverified",visibility="player",
            sources=sources,era=ERA,**fields))
        if xy is not None:
            proposals[map_id]["geometry"][ident] = xy
    annotations=[]
    for loc in atlas["labels"]:
        ident=loc["id"]
        if loc["status"]=="context" or ident=="unmaking-presence":
            annotations.append(dict(id=ident,mapId=celestial,name=loc["label"],visibility="player",
                                    sources=loc["sources"],note=loc.get("note")))
            continue
        feature(ident,loc["label"],map_for[ident],loc["symbol"],loc["sources"],
                atlasStatus=loc["status"],aliases=[],note=loc.get("note"))
    features["dsi-in-greyhaven"]["properties"].update(entityRef="entities/factions/dragon-slayer-academy.md",
        aliases=["Dragon Slayer Academy","Dragon Slayer Initiative"],parentRegion="greyhaven-valley")
    features["ashvale-grand-arena"]["properties"]["parentRegion"]=estate
    features["ashvale-grand-arena"]["properties"]["discoveryStatus"]="discovered"
    features["greyhaven-valley"]["properties"]["localMapId"]="greyhaven-valley"
    for ident in features.keys() & maps.keys():
        features[ident]["properties"]["localMapId"]=ident
    features["dsi-in-greyhaven"]["properties"]["localMapId"]="dsi-academy"
    features["aetherion-grand-transit-city"]["properties"]["parentRegion"]="aetherion"
    features["elarian-enclave"]["properties"]["parentRegion"]="elaris"
    geo_text=(ROOT/"entities/mechanics/world-geography.md").read_text()
    geography=json.loads(re.search(r"```json\n(.*?)\n```",geo_text,re.S)[1])
    for node in geography["nodes"]:
        ident=node["id"]
        if ident not in features:
            entry=index[ident]
            feature(ident,entry["title"],"vellorin" if node["kind"] in {"village","town","city","settlement","hamlet"} else None,
                    "settlement" if node["kind"] in {"village","town","city","settlement","hamlet"} else "site",[entry["path"]])
        parents=[edge["id"] for edge in node["parents"] if edge["classification"]!="PROPOSED"]
        if len(parents)==1:
            features[ident]["properties"].setdefault("parentRegion",parents[0])
    def place(map_id, coordinates):
        for ident,xy in coordinates.items():
            proposals[map_id]["geometry"][ident]=point(xy)
    place("vellorin",{
        "caelthorne":[524,401],"eastrun":[618,421],"ashvale-estate":[613,417],"ashvale-lodge":[610,412],
        "therons-commercial-estate":[633,425],"briarfall-crossing":[625,426],"brackenford":[589,229],
        "briarstone-cottage":[588.4,229],"blackthorn-north-waystation":[587,228],"blackthorn-watch":[586,250],
        "westbridge":[410,427],"ironhollow-hold":[270,350],"rivermere":[497,626],"greyhaven-valley":[655,438],
        "greyhaven-mill":[646,444],"silverbrook":[406,533],"stoneford":[314,393],"southbank-landing":[495,656],
        "windmere":[689,296],"aereth":[899,560],"vaelcrest":[930,520],"nareth":[950,588],"velshore":[993,640],
        "mount-vaelspire":[502,160],"mount-elarion":[685,149],"hollow-veil":[502,160],"hollow-first-hour":[685,149],
        "stormspire-peaks":[838,284],"frostspire-peaks":[587,116],"elderwood-basin":[390,555],
        "three-pillars-valley":[706,256],"highwind-plateau":[895,420],"rootward-settlement":[437,541],
        "northwatch-crossing":[613,257],"ninth-vault":[554,303],"mirror-foundation":[554,303],
        "lake-veyl-island-sanctuary":[925,622]})
    def shape(ident,name,map_id,category,geometry,source="docs/phase2-geography-map-spec.md",**fields):
        if ident not in features:
            feature(ident,name,map_id,category,[source],geometry,**fields)
        else:
            features[ident]["properties"].update(category=category,**fields)
            proposals[map_id]["geometry"][ident]=geometry
    shape("vellorin","Vellorin","vellorin","land",polygon([108,417],[155,244],[235,146],[382,90],[536,51],[691,72],
        [828,150],[982,211],[1070,346],[1100,523],[1057,673],[981,740],[846,771],[713,723],[577,758],
        [439,787],[322,721],[238,692],[154,571]))
    for ident,coords in {
        "valedorn":[[380,260],[675,260],[723,420],[666,540],[405,490],[355,389]],
        "ironhollow-holds":[[166,250],[263,175],[379,226],[380,260],[355,389],[405,490],[320,498],[212,425]],
        "elyndor":[[250,521],[404,497],[542,535],[493,600],[435,699],[324,681]],
        "rivermere-league":[[542,535],[669,553],[690,684],[578,735],[435,699],[493,600]],
        "frostmarch":[[380,112],[545,65],[684,87],[795,162],[750,255],[675,260],[380,260],[379,226]],
        "tiravel":[[825,373],[962,320],[1053,438],[1071,564],[1028,678],[963,728],[827,704],[784,545]],
    }.items():
        shape(ident,ident,"vellorin","territory",polygon(*coords),ownerRef=features[ident]["properties"]["entityRef"])
    for ident,name,category,geom in [
        ("lake-veyl","Lake Veyl","water",polygon([892,595],[920,585],[951,604],[962,624],[942,648],[905,646],[883,626])),
        ("bracken-river","Bracken River","river",line([602,162],[597,201],[589,229],[577,259],[550,285],[522,345],[466,410],[401,471],[335,529],[252,584],[185,614])),
        ("frostspire-zone","Frostspire uplands","elevation",polygon([462,115],[568,89],[704,104],[733,150],[654,190],[526,183])),
        ("stormspire-zone","Stormspire uplands","elevation",polygon([749,215],[810,192],[907,234],[943,289],[895,341],[794,325])),
        ("elderwood-forest","Elderwood Forest","forest",polygon([272,531],[365,492],[455,504],[500,543],[432,595],[359,607],[299,582])),
        ("eastrun-plains","Eastrun plains","terrain",polygon([467,355],[572,334],[676,379],[693,469],[610,507],[503,477])),
    ]:
        shape(ident,name,"vellorin",category,geom)
    for row in atlas["connections"]:
        a,b=row["endpoints"]
        if row["sheet"]=="III":
            ident=f"{a}--{b}"
            gateways[ident]=dict(id=ident,origin=a,destination=b,bidirectional=a=="aetherion",
                status="verified",available=True,visibility="player",sources=[row["source"]],
                requirements=[row["note"]],distanceMeters=None,seconds=None,mana=None,cost=None)
            continue
        source=(ROOT/row["source"]).read_text()
        data=json.loads(re.search(r"```json\n(.*?)\n```",source,re.S)[1])
        ident=Path(row["source"]).stem
        access=data["accessibility"]
        checks={"walking":"walking","horseback":"riding","wagon":"wagon"}
        modes=[name for name,key in checks.items() if access.get(key) is True]
        if row["status"]=="proposed" or not modes:
            modes=[name for name,key in checks.items() if access.get(key) is not False]
        requirements=[str(data[k]) for k in ("known_hazards","toll_requirements","seasonal_restrictions") if data[k] is not None]
        routes[ident]=dict(id=ident,mapId="vellorin",origin=a,destination=b,
            bidirectional=data["bidirectional"] and data["reverse_status"]!="PROPOSED",
            status=row["status"],available=False,visibility="player",sources=[row["source"]],
            geometry=None,routeType=data["road_type"],evidence={k:data[k] for k in ("durations","distance","reverse_status")},
            terrainMultiplier=1,modes=modes,mana=None,cost=None,requirements=requirements)
        draft=proposals["vellorin"]["geometry"]
        if a in draft and b in draft and draft[a]["type"]==draft[b]["type"]=="Point":
            x,y=draft[a]["coordinates"]; xx,yy=draft[b]["coordinates"]
            proposals["vellorin"]["geometry"][ident]=line([x,y],[(2*x+xx)/3,(y+2*yy)/3],[xx,yy])
    for ident,a,b in [("draft-eastrun-caelthorne","eastrun","caelthorne"),
                      ("draft-caelthorne-blackthorn","caelthorne","blackthorn-watch")]:
        routes[ident]=dict(routes["route-caelthorne-eastrun"],id=ident,origin=a,destination=b,bidirectional=False,
            status="proposed",evidence={},sources=["docs/phase2-geography-map-spec.md"])
        proposals["vellorin"]["geometry"][ident]=line(*(proposals["vellorin"]["geometry"][i]["coordinates"] for i in (a,b)))
    estate_positions={
        "ashvale-grand-arena":[480,410],"worldroot-grove":[440,1100],"eternal-orchard":[980,1100],
        "celestial-observatory":[1320,240],"godforge":[1570,600],"industrial-district":[1790,640],
        "celestial-guest-sanctuary":[1230,1140],"estate-utilities":[1900,1130],"healing-springs":[265,1180]}
    place(estate,estate_positions)
    shape("evergreen-trail","Evergreen Trail",estate,"trail",line([350,760],[1050,760],[1050,1260],[350,1260],[350,760]),
        recordedLengthMeters=2400)
    for ident,name,x,y in [
        ("dragon-combat-grounds","Outdoor dragon combat grounds",670,270),("spectator-facilities","Spectator facilities",390,550),
        ("botanical-research","Botanical research and Time Chamber module",760,1010),("visitor-pavilions","Visitor pavilions",830,790),
        ("quiet-pond","Quiet pond",300,970),("waterfront","Waterfront",480,1340),
        ("artisan-facilities","Artisan facilities",1650,770),("celestial-manufacturing","Celestial manufacturing",1890,780),
        ("skyfleet-hangars","Skyfleet hangars and Ark facilities",1840,310),("animal-sanctuary","Animal sanctuary",1230,1330),
        ("wyvern-grounds","Wyvern flight grounds",1620,1180),("commercial-market","Commercial market",900,470),
        ("event-facilities","Event facilities",770,610),("estate-defenses","Estate defenses",1970,980),
        ("estate-administration","Administration and storage",1210,620)]:
        feature(ident,name,estate,"property",["entities/locations/therons-commercial-estate.md"],point([x,y]))
    for ident,name,corners in [
        ("commercial-estate-boundary","Proposed estate grounds",[[80,110],[2050,110],[2110,1450],[150,1500]]),
        ("arena-footprint","Proposed arena footprint",[[390,340],[570,340],[585,460],[520,505],[400,485],[365,420]]),
        ("orchard-block","Proposed orchard block",[[855,1015],[1010,1015],[1020,1200],[855,1200]]),
        ("grove-block","Proposed Grove protection area",[[375,1010],[620,1010],[620,1215],[375,1215]]),
    ]:
        source="entities/locations/therons-commercial-estate.md"
        feature(ident,name,estate,"terrain",[source],polygon(*corners),relatedFeature={
            "commercial-estate-boundary":estate,"arena-footprint":"ashvale-grand-arena",
            "orchard-block":"eternal-orchard","grove-block":"worldroot-grove"}[ident])
    for prefix,count,radius in [("arena-obelisk",8,125),("arena-module",44,166)]:
        import math
        geom=dict(type="MultiPoint",coordinates=[[round(480+radius*math.cos(i*2*math.pi/count),2),
            round(410+radius*math.sin(i*2*math.pi/count),2)] for i in range(count)])
        feature(prefix,prefix.replace("-"," ").title(),estate,"arcane",["entities/locations/ashvale-grand-arena.md"],geom)
    for m, rows in {
        "ashvale-lodge":[("lodge-court","Merchant court",340,230),("lodge-forge","Lodge forge",500,235),("lodge-springs","Lodge Healing Springs",230,345)],
        "greyhaven-valley":[("dsi-regional-marker","DSI Academy grounds",780,460)],
        "dsi-academy":[],
        "valedorn":[("valedorn-capital-inset","Caelthorne",270,210)],
        "aetherion":[("aetherion-restoration","Grand Transit City restoration area",660,425)],
        "elaris":[("elaris-gateway-site","Living gateway district",540,350)],
        "verdant-refuge":[("verdant-contact","Peaceful contact area",370,285)],
        "ivory-expanse":[("ivory-sanctuary","Preservation sanctuary",370,315)],
    }.items():
        for ident,name,x,y in rows:
            feature(ident,name,m,"property",[maps[m]["entityRef"] or (features.get(m,{}).get("properties",{}).get("sources") or [CHRONICLE])[0]],point([x,y]))
    place("dsi-academy",{"dsi-in-greyhaven":[180,120]})
    place("aetherion",{"aetherion-grand-transit-city":[630,360],"aetherion-institute":[530,270]})
    place("elaris",{"elarian-enclave":[390,260]})
    place("holdings",{"crownway-property":[360,220],"westwind-coastal-estate":[635,380],"dragon-friendship-retreat":[525,150]})
    for i,ident in enumerate(["equilibrium-sanctuary","first-citadel","primordial-forge","ancestral-dragon-grounds",
        "forbidden-canopy","crystalroot-basin","everlasting-gardens","citadel-departure-station","primordial-wildlands","apex-base",
        "living-archive","hall-of-continuance","upper-currents"]):
        if ident not in features:
            feature(ident,ident.replace("-"," ").title(),"worldroot","realm",
                    ["entities/creatures/vaelzoryn.md" if ident=="upper-currents" else CHRONICLE])
        xy=[160+(i%4)*235,125+(i//4)*140]
        place("worldroot",{ident:xy})
        feature(f"vertical-{ident}",features[ident]["properties"]["name"],"worldroot-vertical","realm",
            features[ident]["properties"]["sources"],point([xy[0],xy[1],760-(i//4)*180]),relatedFeature=ident)
    for i,ident in enumerate(["hollow-veil-boundary","worldroot","sovereign-frontier","aetherion","elaris","verdant-refuge","ivory-expanse","sevenfold-haven"]):
        place(realm,{ident:[130+(i%4)*240,185+(i//4)*255]})
    for i,ident in enumerate([ident for ident in features if features[ident]["properties"]["mapId"]==celestial]):
        place(celestial,{ident:[140+(i%4)*270,120+(i//4)*155]})
    for label,count,radius in [("primary",6,30),("secondary",12,53),("outer",24,76)]:
        import math
        feature(f"barrier-{label}",f"Eternal Barrier {label} nodes",celestial,"arcane",["entities/locations/eternal-barrier.md"],
            dict(type="MultiPoint",coordinates=[[round(950+radius*math.cos(i*2*math.pi/count),2),
                    round(275+radius*math.sin(i*2*math.pi/count),2)] for i in range(count)]))
    maps["aetherion"]["entryIds"]=maps["aetherion"]["exitIds"]=["aetherion"]
    maps["elaris"]["entryIds"]=maps["elaris"]["exitIds"]=["elaris"]
    maps["worldroot"]["entryIds"]=["worldroot"]
    maps["valedorn"]["anchor"]={"parentPoint":[524,401],"localPoint":[270,210],"ratio":None}
    profiles={i:dict(speedKph=None,status="unknown",requiresAvailability=True) for i in (
        "walking","horseback","battlehorse","wagon","sovereign-wagon","maritime","airship","wyvern","magic-flight","spatial","celestial-ark","gateway")}
    for i,speed in {"walking":4,"horseback":8,"wagon":4.5}.items():
        profiles[i].update(draftSpeedKph=speed)
    return (dict(schemaVersion=1,maps=maps,features=features,routes=routes,gateways=gateways,annotations=annotations,
                 profiles=profiles,atlasSource=ATLAS,era=ERA,importCounts=dict(labels=len(atlas["labels"]),connections=len(atlas["connections"]))),
            dict(schemaVersion=1,id="year860-worldforge-v1",groups=proposals,era=ERA))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="New staging directory; merge changes through review.")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    catalog,proposal=build()
    write(args.output/"catalog.json",catalog)
    write(args.output/"year860-worldforge-v1.json",proposal)
