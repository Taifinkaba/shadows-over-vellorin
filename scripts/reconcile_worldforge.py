"""Build the reviewable v2 proposal from the immutable v1 catalog and geometry."""
from copy import deepcopy
import argparse
import json
import math
from pathlib import Path

if __package__:
    from .worldforge import ROOT, MAPS, PROPOSAL, read, route_units
else:
    from worldforge import ROOT, MAPS, PROPOSAL, read, route_units

ESTATE="therons-commercial-estate"
ACRE=4046.8564224
ARCHIVE="archive/legacy-modules/world/03-3-world-map-and-regions.md"
CLOSE="changes/chronicles/year860-day365-eternal-legacy.md"
OPEN="entities/quests/year860-continuing-investigations.md"
GEO="entities/mechanics/world-geography.md"
ESTATE_SOURCE="entities/locations/therons-commercial-estate.md"
ARENA_SOURCE="entities/locations/ashvale-grand-arena.md"
FRONTIER_SOURCE="entities/locations/sovereign-frontier.md"
BARRIER_SOURCE="entities/locations/eternal-barrier.md"


def point(*xy):
    return {"type":"Point","coordinates":list(xy)}


def polygon(*vertices):
    ring=[list(vertex) for vertex in vertices]
    return {"type":"Polygon","coordinates":[ring+[ring[0]]]}


def line(*vertices):
    return {"type":"LineString","coordinates":[list(vertex) for vertex in vertices]}


def box(x,y,w,h):
    return polygon((x,y),(x+w,y),(x+w,y+h),(x,y+h))


def build():
    base=read(MAPS/"catalog.json")
    draft=read(PROPOSAL)
    out={"id":"year860-worldforge-v2","schemaVersion":1,"era":draft["era"],
         "groups":draft["groups"],"updates":{key:{} for key in ("maps","features","routes")},
         "retiredRoutes":["draft-caelthorne-blackthorn","draft-eastrun-caelthorne"],
         "dependencies":{"borders":["landmass"],"settlements":["landmass"],"terrain":["landmass"],
                         "transport":["landmass","settlements"]}}
    groups=out["groups"]
    updates=out["updates"]

    def frame(ident,name,parent,approval,bounds=(720,490),scale=None,entity=None,relation="context"):
        meta=deepcopy(base["maps"]["ashvale-lodge"])
        meta.update(id=ident,name=name,parent=parent,bounds=list(bounds),relation=relation,
                    coordinateSystem="cartesian" if scale else "schematic",
                    scale=None,entityRef=entity,approvalGroup=approval,entryIds=[],exitIds=[])
        updates["maps"][ident]=meta
        groups[ident]={"scale":scale,"geometry":{}}

    def feature(ident,name,frame_id,category,source,geometry=None,**properties):
        original=base["features"].get(ident)
        row=deepcopy(original) if original else dict(type="Feature",id=ident,geometry=None,properties=dict(
            era=draft["era"],visibility="player",placementStatus="unknown",discoveryStatus="unverified",entityRef=None))
        row["properties"].update(name=name,mapId=frame_id,category=category,sources=[source],**properties)
        updates["features"][ident]=row
        if original:
            previous=original["properties"]["mapId"]
            if previous in groups:
                groups[previous]["geometry"].pop(ident,None)
        if geometry:
            groups[frame_id]["geometry"][ident]=geometry

    def pin(ident,name,frame_id,xy,source,category="property",**fields):
        feature(ident,name,frame_id,category,source,point(*xy),**fields)

    for ident,row in base["features"].items():
        p=row["properties"]
        status=p.get("atlasStatus")
        existence={"approved-design":"historical-design","historical":"confirmed","proposed":"proposed",
                   "unverified":"unresolved","incomplete":"confirmed","unresolved":"unresolved"}.get(status,"confirmed")
        revised=deepcopy(row)
        revised["properties"].update(existenceStatus=existence,ownershipStatus="unknown")
        updates["features"][ident]=revised

    # The known region retains its original coordinate extent. The canvas adds sea to the east.
    updates["maps"]["vellorin"]={**base["maps"]["vellorin"],"bounds":[1530,850],
                                  "knownRegionBounds":[1200,850],"approvalGroup":"regional"}
    island=polygon((1210,493),(1250,443),(1310,421),(1370,434),(1410,465),(1452,516),
                   (1469,572),(1442,592),(1453,626),(1400,663),(1330,667),(1291,638),(1240,621),(1219,580))
    feature("tiravel-island","Tiravel coastline","vellorin","land","entities/locations/tiravel.md",island)
    feature("tiravel","Tiravel","vellorin","territory","entities/locations/tiravel.md",island,
            ownershipStatus="independent",localMapId="tiravel")
    frame("tiravel","Tiravel island","vellorin","regional",(310,300),1000,"entities/locations/tiravel.md")
    local=polygon(*[(x-1180,y-390) for x,y in island["coordinates"][0][:-1]])
    feature("tiravel-local-coast","Tiravel island","tiravel","land","entities/locations/tiravel.md",local)
    feature("tiravel-ridges","Proposed island ridges","tiravel","elevation","entities/locations/tiravel.md",
            polygon((110,90),(191,68),(228,130),(145,169)),existenceStatus="proposed",elevationBand="uplands")
    pin("tiravel-harbor-candidate","Proposed maritime landing","tiravel",(258,204),"entities/locations/tiravel.md",
        "water",existenceStatus="proposed",note="Harbor candidate only. No named settlement, sailing duration or maritime connection is established.")
    for ident,coordinates in {
        "northern-marches":[(530,195),(669,195),(682,270),(545,287)],
        "northern-highlands":[(444,95),(734,93),(792,224),(645,228),(474,209)],
    }.items():
        feature(ident,base["features"][ident]["properties"]["name"],"vellorin","administrative",GEO,
                polygon(*coordinates),overlapReason="Regional context overlay; no inferred sovereign claim.")
    feature("unassigned-east","Eastern territorial limits unresolved","vellorin","unresolved",GEO,
            polygon((801,374),(962,320),(1053,438),(1071,564),(1028,678),(963,728),(827,704),(784,545)),
            existenceStatus="unresolved")
    historical={
        "stoneveil-ranges":("Stoneveil Ranges","elevation",(229,277)),
        "withered-vale":("Withered Vale","terrain",(550,687)),
        "emberwastes":("Emberwastes","elevation",(336,652)),
        "ashen-marches":("Ashen Marches","site",None),
        "dunmere":("Dunmere","settlement",(632,407)),
        "hearthford":("Hearthford","settlement",(615,431)),
        "red-quarry":("Red Quarry","settlement",(299,366)),
        "whiteglass-outpost":("Whiteglass Outpost","settlement",(572,145)),
        "whiteglass-pass":("Whiteglass Pass","mountain",(555,128)),
        "shrine-of-first-snow":("Shrine of First Snow","site",None),
        "cinderfall-caldera":("Cinderfall Caldera","site",None),
        "moonveil-grove":("Moonveil Grove","site",None),
        "sunspire-temple":("Sunspire Temple","site",None),
        "gate-of-a-thousand-steps":("Gate of a Thousand Steps","site",None),
        "vault-of-echoing-names":("Vault of Echoing Names","site",None),
        "sundial-throne":("Sundial Throne","site",None),
    }
    for ident,(name,kind,xy) in historical.items():
        feature(ident,name,"vellorin",kind,ARCHIVE,point(*xy) if xy else None,
                existenceStatus="historical-design" if kind=="settlement" else "unresolved" if xy is None else "confirmed",
                discoveryStatus="unverified",
                note="Archival reference. Present conditions, exact historical placement and any current occupancy are unverified.")
    for ident,parent in {
        "dunmere":"eastrun","whiteglass-outpost":"frostspire-peaks","sovereign-vault":"ashvale-lodge",
        "blackwater-exchange":"westbridge","mirror-repository":"westbridge","stormspire-ward-station":"stormspire-peaks",
        "suspended-sanctuary":"aereth","hollow-veil":"mount-vaelspire","hollow-first-hour":"mount-elarion",
        "lake-veyl-island-sanctuary":"lake-veyl","briarstone-cottage":"brackenford",
    }.items():
        updates["features"][ident]["properties"]["parentRegion"]=parent
    groups["vellorin"]["geometry"]["bracken-river"]["coordinates"][-1]=[154+84*43/121,614]
    water=[
        ("bracken-tributary","Proposed Bracken tributary",[(638,197),(601,214),(589,229)],"bracken-river"),
        ("briarfall-water","Unnamed proposed Briarfall watercourse",[(660,395),(625,426),(613,446),(592,474)],None),
        ("rivermere-outlet","Proposed Rivermere waterway",[(578,547),(518,591),(497,626),(472,701),(439,787)],None),
    ]
    for ident,name,vertices,parent in water:
        feature(ident,name,"vellorin","river",GEO,line(*vertices),existenceStatus="proposed",
                drainsInto=parent,flow="coordinate-order",evidenceGrade="proposed watershed; elevations unmeasured")
    for ident,name,verts,band in [
        ("stoneveil-uplands","Stoneveil western highlands",[(181,318),(235,221),(316,235),(351,315),(285,345)],"uplands"),
        ("emberwastes-volcanic","Southwestern volcanic belt",[(305,622),(345,598),(403,623),(382,686),(331,685)],"volcanic"),
        ("frostspire-snowfields","Frostspire snowfields",[(510,127),(561,98),(628,103),(686,130),(619,152)],"snowline"),
    ]:
        feature(ident,name,"vellorin","elevation",ARCHIVE,polygon(*verts),existenceStatus="proposed",elevationBand=band)

    mortal=groups["vellorin"]["geometry"]
    for ident in out["retiredRoutes"]:
        mortal.pop(ident,None)
    # Length adjustments are independent route designs; historical times stay in route evidence.
    mortal["route-eastrun-briarfall"]=line((618,421),(619,418.6),(622,419.8),(624,424),(625,426))
    mortal["route-ashvale-eastrun"]=line((613,417),(615,417),(616,420),(618,421))
    mortal["route-waystation-brackenford"]=line((587,228),(587.4,229.2),(588.2,229.4),(589,229))
    for ident,xy in {"caelthorne":[524,401],"ironhollow-hold":[330,350],"rivermere":[518,600],
                     "blackthorn-watch":[577,265]}.items():
        mortal[ident]=point(*xy)
    for ident,row in base["routes"].items():
        if ident not in mortal:
            continue
        coords=mortal[ident]["coordinates"]
        for edge,key in [(0,"origin"),(-1,"destination")]:
            coords[edge]=mortal[row[key]]["coordinates"]
    for ident,a,b,coords,source in [
        ("route-vaelspire-caelthorne-expedition","mount-vaelspire","caelthorne",[(502,160),(482,207),(505,325),(524,401)],"changes/chronicles/year853-day52.md"),
        ("route-caelthorne-westbridge-expedition","caelthorne","westbridge",[(524,401),(479,415),(410,427)],"changes/chronicles/year853-day52.md"),
        ("route-eastrun-caelthorne-review","eastrun","caelthorne",[(618,421),(586,400),(550,404),(524,401)],"entities/locations/route-caelthorne-eastrun.md"),
    ]:
        row=dict(base["routes"]["route-caelthorne-eastrun"],id=ident,origin=a,destination=b,bidirectional=False,
                 status="historical" if "expedition" in ident else "proposed",sources=[source],available=False,
                 routeType="road",modes=["walking"],evidence={"note":"Reported itinerary; seven days included contracts, rest and resupply."}
                 if "expedition" in ident else {"note":"Reverse direction is a distinct proposal sharing the forward corridor design."})
        updates["routes"][ident]=row
        mortal[ident]=line(*coords)
    mortal["route-caelthorne-eastrun"]=line(*reversed(mortal["route-eastrun-caelthorne-review"]["coordinates"]))

    for ident in ("valedorn","ironhollow-holds","elyndor","frostmarch","rivermere-league","northern-marches"):
        if ident not in groups:
            frame(ident,base["features"][ident]["properties"]["name"],"vellorin","regional",entity=base["features"][ident]["properties"]["entityRef"])
        updates["features"][ident]["properties"]["localMapId"]=ident
        if ident!="valedorn":
            r=mortal[ident]["coordinates"][0]
            xs,ys=zip(*r)
            local_poly=polygon(*[(60+(x-min(xs))*560/(max(xs)-min(xs)),55+(y-min(ys))*350/(max(ys)-min(ys)))
                                 for x,y in r[:-1]])
            feature(f"{ident}-inset-area","Proposed regional extent",ident,"terrain",GEO,local_poly,existenceStatus="proposed")
    for ident,parent,names in [
        ("caelthorne","valedorn",["Crown archives","Guild district","Market","City gate"]),
        ("eastrun","valedorn",["Village center","Trade road","Field approach"]),
        ("brackenford","northern-marches",["Village center","Mill Lane","River crossing"]),
        ("westbridge","vellorin",["Blackwater Exchange","Mirror Repository","Trade approach"]),
        ("ironhollow-hold","ironhollow-holds",["Smithing quarter","Fortified approach"]),
        ("rivermere","rivermere-league",["River frontage","Trade landing"]),
        ("aereth","vellorin",["Settlement core","Suspended Sanctuary access"]),
        ("vaelcrest","vellorin",["Settlement core","Highland approach"]),
        ("nareth","vellorin",["Settlement core","Lakeside approach"]),
        ("velshore","vellorin",["Settlement core","Shore access"]),
    ]:
        owner=base["features"][ident]["properties"]["entityRef"]
        frame(ident,base["features"][ident]["properties"]["name"],parent,"regional",entity=owner)
        updates["features"][ident]["properties"]["localMapId"]=ident
        for i,name in enumerate(names):
            known={"Blackwater Exchange":"blackwater-exchange","Mirror Repository":"mirror-repository"}.get(name)
            key=known or f"{ident}-plan-{i+1}"
            pin(key,name,ident,(145+i*125,170+(i%2)*110),base["features"][key]["properties"]["entityRef"] if known else owner,
                existenceStatus="confirmed" if known else "proposed",parentRegion=ident)
    for i,name in enumerate(["Classrooms","Training yards","Administration","Storage","Healing support","Student commons","Dragon Slayer practice"]):
        pin(f"dsi-plan-{i+1}",name,"dsi-academy",(55+i%4*75,65+i//4*100),
            "entities/factions/dragon-slayer-academy.md",existenceStatus="proposed",parentRegion="dsi-in-greyhaven")

    # Exact acreage fixes the area, not the historical boundary bearings.
    owned=box(200,220,1330,280*ACRE/1330)
    feature("commercial-estate-boundary","Commercial Estate · 280 acres",ESTATE,"owned",ESTATE_SOURCE,owned,
            ownershipStatus="confirmed-owner",establishedAcres=280,parentRegion=ESTATE)
    feature("estate-expansion","Potential expansion · unpurchased",ESTATE,"expansion",ESTATE_SOURCE,
            box(1530,220,560,1090),ownershipStatus="proposed-acquisition",existenceStatus="proposed")
    eg=groups[ESTATE]["geometry"]
    for ident in list(eg):
        coords=eg[ident]["coordinates"]
        def shrink(geom):
            if isinstance(geom[0],(int,float)):
                return [round(260+geom[0]*.59,3),round(240+geom[1]*.54,3)]
            return [shrink(v) for v in geom]
        if ident not in {"commercial-estate-boundary","estate-expansion"}:
            eg[ident]["coordinates"]=shrink(coords)
    # A curved closed loop with terrain and public stops along its route.
    angles=[2*math.pi*i/64 for i in range(64)]
    loop=[(380*math.cos(t)*(1+.12*math.sin(3*t)),320*math.sin(t)*(1+.09*math.cos(5*t))) for t in angles]
    loop.append(loop[0]); ratio=2400/route_units(line(*loop))
    loop=[(round(860+x*ratio,3),round(645+y*ratio,3)) for x,y in loop]
    eg["evergreen-trail"]=line(*loop)
    for i,name,index in [(1,"Grove courtyard",31),(2,"Orchard viewing",19),(3,"Waterfront overlook",12),(4,"Resting pavilion",6),
                         (5,"Medicinal garden",41),(6,"Starbloom display",52),(7,"Visitor entrance",60)]:
        pin(f"evergreen-stop-{i}",name,ESTATE,loop[index],"entities/factions/sovereign-botanical-division.md",
            existenceStatus="proposed",parentRegion="evergreen-trail")
    pin("dragon-friendship-retreat","Dragon Friendship Retreat",ESTATE,(1390,326),
        "entities/locations/dragon-friendship-retreat.md",parentRegion=ESTATE,localMapId="dragon-friendship-retreat",
        ownershipStatus="confirmed-owner")
    places={
        "crownway-property":(60,"holdings"),"westwind-coastal-estate":(120,"holdings"),
        "briarstone-cottage":(None,"brackenford"),"dragon-friendship-retreat":(None,ESTATE),
        "ashvale-grand-arena":(None,ESTATE),"godforge":(None,ESTATE),
        "celestial-observatory":(None,ESTATE),"observatory-of-first-light":(None,"holdings"),
        "botanical-division":(None,ESTATE),
    }
    for ident,(acres,parent) in places.items():
        owner=base["features"].get(ident,{}).get("properties",{}).get("entityRef")
        frame(ident,ident.replace("-"," ").title(),parent,"holdings",(1150,850) if acres else (720,490),
              1 if acres else None,owner)
        if ident in updates["features"]:
            updates["features"][ident]["properties"]["localMapId"]=ident
        if acres:
            feature(f"{ident}-owned","Proposed owned parcel outline",ident,"owned",owner,
                    box(55,55,790,acres*ACRE/790),establishedAcres=acres,ownershipStatus="confirmed-owner")
    for i,name in enumerate(["Private pavilion and hearth","Strategy table","Natural-form resting terraces","Voluntary dragon approach"]):
        pin(f"retreat-plan-{i+1}",name,"dragon-friendship-retreat",(150+i*125,165+i%2*140),
            "entities/locations/dragon-friendship-retreat.md",existenceStatus="proposed",parentRegion="dragon-friendship-retreat")
    for frame_id,label in [("godforge","Manufacturing zone"),("celestial-observatory","Observational precinct"),
                           ("observatory-of-first-light","Research hall"),("botanical-division","Protected research and public gardens")]:
        pin(f"{frame_id}-review",label,frame_id,(305,226),ESTATE_SOURCE,existenceStatus="proposed")
    eg["waterfront"]=point(*loop[12])
    eg["visitor-pavilions"]=point(*loop[6])
    pin("retreat-holdings-reference","Retreat · estate cross-reference","holdings",(525,150),
        "entities/locations/dragon-friendship-retreat.md","realm",relatedFeature="dragon-friendship-retreat",
        localMapId="dragon-friendship-retreat",note="Editorial reference to the facility inside the Commercial Estate.")
    for ident in ("arena-obelisk","arena-module"):
        eg.pop(ident,None)
    arena="ashvale-grand-arena"
    for ident,name,kind,g in [
        ("arena-structure","Arena footprint","terrain",box(105,95,430,290)),
        ("arena-floor","Competition floor","terrain",box(215,170,220,145)),
        ("arena-spectators","Protected spectator areas","terrain",box(135,125,370,230)),
        ("arena-medical","Medical access","property",point(491,375)),
        ("arena-evacuation","Evacuation access","trail",line((493,376),(530,408),(610,408))),
        ("arena-emergency","Independent emergency protection","arcane",point(111,418)),
        ("arena-outdoor-grounds","Independent natural-form dragon grounds","terrain",box(550,105,125,170)),
    ]:
        feature(ident,name,arena,kind,ARENA_SOURCE,g,parentRegion=arena,existenceStatus="proposed")
    for group,count,center,radii in [
        ("phase-vi-test",2,(130,218),(0,95)),("combat-obelisk",6,(325,240),(127,90)),
        ("spectator-protection",24,(325,240),(179,105)),("stabilization",12,(325,240),(209,134)),
        ("combat-containment",8,(325,240),(106,64)),
    ]:
        for i in range(count):
            t=math.tau*i/count + (math.pi/2 if group=="phase-vi-test" else 0)
            xy=(round(center[0]+radii[0]*math.cos(t),2),round(center[1]+radii[1]*math.sin(t),2))
            pin(f"arena-{group}-{i+1:02}",f"{group.replace('-',' ').title()} {i+1}",arena,xy,ARENA_SOURCE,
                "arcane",parentRegion=arena,engineeringGroup=group,existenceStatus="confirmed")

    # Worldroot architectural elevations remain schematic; only the Upper Currents' relative position is constrained.
    wg=groups["worldroot"]["geometry"]
    vg=groups["worldroot-vertical"]["geometry"]
    for ident in list(vg):
        if ident!="vertical-upper-currents":
            vg.pop(ident)
    vg["vertical-upper-currents"]=point(660,165,825)
    wg["upper-currents"]=point(660,165)
    for ident,name,x,z in [
        ("worldroot-roots","Root regions",380,110),("worldroot-trunk","Central trunk",460,365),
        ("worldroot-branches","Branch and floating lands",630,550),("worldroot-canopy","Canopy",515,708),
        ("worldroot-beyond-canopy","Beyond-canopy access",827,750),
    ]:
        pin(ident,name,"worldroot-vertical",(x,330,z),"entities/mechanics/worldroot-transit.md",
            "realm",existenceStatus="proposed")
    for ident,name,coords in [
        ("worldroot-trunk-profile","Proposed Worldroot trunk silhouette",[(330,330,45),(412,330,260),(445,330,490),
            (360,330,590),(230,330,665),(391,330,682),(490,330,600),(592,330,675),(766,330,666),
            (624,330,595),(525,330,497),(517,330,266),(631,330,45),(473,330,133)]),
    ]:
        feature(ident,name,"worldroot-vertical","forest","entities/mechanics/worldroot-transit.md",
                line(*coords,coords[0]),existenceStatus="proposed")
    for i,(x,y) in enumerate([(205,280),(544,390),(696,526)]):
        feature(f"worldroot-floating-zone-{i+1}",f"Proposed floating-land region {i+1}","worldroot","terrain",
                "entities/mechanics/worldroot-transit.md",polygon((x,y),(x+83,y-44),(x+168,y-16),(x+191,y+61),(x+77,y+89)),
                existenceStatus="proposed")
    for i,(x,y) in enumerate([(333,303),(645,422),(814,573)]):
        feature(f"worldroot-waterfall-{i+1}",f"Proposed waterfall descent {i+1}","worldroot","river",
                "entities/mechanics/worldroot-transit.md",line((x,y),(x+8,y+35),(x+14,y+69)),
                existenceStatus="proposed")
    frame("worldroot-archives","Living Archive and Hall of Continuance","worldroot","worldroot")
    for ident,xy in [("living-archive",(210,230)),("hall-of-continuance",(497,230))]:
        pin(ident,base["features"][ident]["properties"]["name"],"worldroot-archives",xy,CLOSE,"realm",
            note="Joint discovery context. Parent building, door connections and exact chamber relationship unresolved.")
    updates["features"]["upper-currents"]["properties"]["note"]="Vaelzoryn dwells within upper Worldroot; exact position is unverified."

    frame("sovereign-frontier","Sovereign Frontier installation","realm-network","realms",entity=FRONTIER_SOURCE)
    frame("aetherion-grand-transit-city","Grand Transit City gateway register","aetherion","realms",
          entity="entities/locations/aetherion-grand-transit-city.md")
    for ident in ("sovereign-frontier","aetherion-grand-transit-city"):
        updates["features"][ident]["properties"]["localMapId"]=ident
    for i,name in enumerate(["Accommodation for forty","Creature habitat 1","Creature habitat 2","Creature habitat 3",
                             "Dragon platform 1","Dragon platform 2","Dragon platform 3","Healing facilities","Laboratory",
                             "Salvage and crafting","Return infrastructure","Water and greenhouse"]):
        pin(f"frontier-facility-{i+1}",name,"sovereign-frontier",(100+i%4*165,100+i//4*135),
            FRONTIER_SOURCE,existenceStatus="confirmed",parentRegion="sovereign-frontier")
    for n in range(1,8):
        feature(f"aetherion-gateway-slot-{n}",f"Unassigned gateway record {n}","aetherion-grand-transit-city","gateway",
                "entities/locations/aetherion-grand-transit-city.md",existenceStatus="confirmed",
                parentRegion="aetherion-grand-transit-city",destination=None,authentication=None,direction=None,
                accessRestrictions=None,restoration=None,operationalStatus=None)
    out["relationships"]=[
        dict(id="frontier-original-approach",origin="hollow-veil-boundary",destination="sovereign-frontier",
             status="historical",qualifier="Approximately 400 m to the original outpost, not the later installation footprint.",sources=[FRONTIER_SOURCE]),
        dict(id="frontier-city-discovery",origin="sovereign-frontier",destination="aetherion-grand-transit-city",
             status="historical",qualifier="Approximately 90 miles beyond the Frontier (about 144.84 km). No surveyed route tariff.",
             sources=["entities/locations/aetherion-grand-transit-city.md"]),
        *[dict(id=f"citadel-{ident}",origin="first-citadel",destination=ident,status=status,qualifier=note,sources=[OPEN])
          for ident,status,note in [("verdant-refuge","historical","Peaceful contact; diplomatic exchange pending."),
                ("ivory-expanse","historical","Preservation sanctuary discovered; assessment outstanding."),
                ("sevenfold-haven","restricted","Authentication 4/7. Full passage unresolved.")]],
        dict(id="convergence-barrier",origin="silent-convergence",destination="eternal-barrier",status="association",
             qualifier="Original lattice and successor protection architecture. Separation unmeasured.",sources=[BARRIER_SOURCE,CLOSE]),
    ]
    for ident in ("eternal-barrier","silent-convergence","crystal-ring-system","astral-archive","dawnforge","starbloom-gardens","veiled-observatory"):
        owner=base["features"][ident]["properties"]["entityRef"]
        frame(ident,base["features"][ident]["properties"]["name"],"celestial-frontier","celestial",entity=owner)
        updates["features"][ident]["properties"]["localMapId"]=ident
    for frame_id, name, xy in [
        ("crystal-ring-system","Schematic crystal ring", (360,235)),
        ("astral-archive","Recorded archive complex",(340,230)),
        ("silent-convergence","Locator for the original lattice context",(315,205)),
        ("silent-convergence","Eternal Barrier engineering cross-reference",(505,325)),
        ("dawnforge","Recorded Dawnforge site",(340,230)),
        ("starbloom-gardens","Recorded celestial botanical site",(340,230)),
        ("veiled-observatory","Recorded observatory site",(340,230)),
    ]:
        source=(base["features"][frame_id]["properties"]["entityRef"] or CLOSE)
        ident=f"{frame_id}-review-{len(groups[frame_id]['geometry'])+1}"
        pin(ident,name,frame_id,xy,source,"celestial",existenceStatus="proposed",
            note="Editorial inset only. Internal geometry, coordinates and operational route remain unverified.",
            **({"relatedFeature":"eternal-barrier","localMapId":"eternal-barrier"} if "cross-reference" in name else {}))
    barrier="eternal-barrier"
    for ident in ("barrier-primary","barrier-secondary","barrier-outer"):
        groups["celestial-frontier"]["geometry"].pop(ident,None)
    for label,count,rx,ry in [("primary",6,92,65),("secondary",12,160,116),("outer",24,238,178)]:
        for i in range(count):
            t=math.tau*(i+.17)/count
            pin(f"eternal-barrier-{label}-{i+1:02}",f"{label.title()} node {i+1}",barrier,
                (round(360+rx*math.cos(t),2),round(245+ry*math.sin(t),2)),BARRIER_SOURCE,"arcane",
                parentRegion=barrier,engineeringGroup=label,existenceStatus="confirmed")
    feature("eternal-barrier-lattice","Original celestial lattice",barrier,"arcane",BARRIER_SOURCE,
            polygon((360,145),(467,245),(360,345),(253,245)),parentRegion=barrier)
    for ident,name,xy in [
        ("monitoring","Control and monitoring",(360,245)),("emergency-isolation","Emergency isolation",(585,420))]:
        pin(f"eternal-barrier-{ident}",name,barrier,xy,BARRIER_SOURCE,"arcane",parentRegion=barrier,existenceStatus="proposed")
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    with args.output.open("x") as stream:
        json.dump(build(),stream,ensure_ascii=False,indent=2)
        stream.write("\n")
