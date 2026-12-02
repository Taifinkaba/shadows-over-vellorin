"""Generate the source-linked v1 to v2 reconciliation index and travel comparison."""
import json
from pathlib import Path
from worldforge import MAPS, V2, load_atlas, route_units

OLD="year860-worldforge-v1"
NEW="year860-worldforge-v2"
ARCHIVE="archive/legacy-modules/world/03-3-world-map-and-regions.md"
GEO="entities/mechanics/world-geography.md"
ESTATE="entities/locations/therons-commercial-estate.md"
CLOSE="changes/chronicles/year860-day365-eternal-legacy.md"
OPEN="state/open-verifications.md"
old=load_atlas(True,edition=OLD)
new=load_atlas(True,edition=NEW)
entries=[
    ("tiravel-island","landmass","confirmed-canon-conflict","tiravel tiravel-island",
     ["entities/locations/tiravel.md"],"Tiravel occupied a mainland polygon.","Separate island with coastal outline, landmass and matching independent territory.",
     "Harbor identity, maritime passage, durations and named island settlements remain unverified."),
    ("stable-scale","landmass","design-constraint","vellorin",[GEO],
     "The original viewport had no room for an independent island.","Preserve 1,200 × 850 km known-region frame at 1 km/unit; extend review viewport east.","Aethoria and planetary dimensions remain unplaced."),
    ("political-topology","borders","design-improvement","valedorn ironhollow-holds rivermere-league northern-marches northern-highlands",
     [GEO],"Northern regions lacked their own overlay.","Administrative overlays remain distinct from five established political realms and independent Tiravel.",
     "Precise regional bounds and ownership of eastern lands remain proposed or unresolved."),
    ("historical-coverage","settlements","missing-historical-coverage","dunmere hearthford red-quarry whiteglass-outpost stoneveil-ranges withered-vale emberwastes ashen-marches",
     [ARCHIVE],"Archive names omitted and some indexed records unplaced.","Import historical region, prospective settlement and dragon-lead records with their separate classifications.",
     "Emberwastes/Ashen Marches relationship and historical dragon identity or presence remain unresolved."),
    ("watersheds","terrain","design-improvement","bracken-river bracken-tributary briarfall-water rivermere-outlet",
     [ARCHIVE,GEO],"Bracken drainage stopped short of the coast.","Draft source-to-coast drainage, tributary, independent Briarfall crossing and directional waterway. Add elevation bands.",
     "Actual river elevation and Briarfall watercourse identity remain unsurveyed."),
    ("road-reconciliation","transport","historical-estimate-difference","route-ashvale-eastrun route-eastrun-briarfall route-vaelspire-caelthorne-expedition route-caelthorne-westbridge-expedition",
     ["entities/mechanics/travel-routes.md","changes/chronicles/year853-day52.md",ARCHIVE],
     "Reported walking times and draft distances diverged; two shortcuts duplicated directions.","Reconcile draft legs, preserve qualifiers, replace duplicate shortcuts with an explicitly separate reverse corridor, and record the seven-day expedition.",
     "Historic mode, live road conditions, winter access and tariff remain uncertain. Seven days is combined itinerary time."),
    ("local-insets","regional","missing-historical-coverage","dsi-in-greyhaven caelthorne brackenford westbridge",
     [GEO,"entities/factions/dragon-slayer-academy.md"],"Local frames were sparse.","Add regional, settlement and institutional layouts with separate DSI campus context.",
     "Campus ownership and unmeasured parent transforms remain unresolved."),
    ("estate-acreage","holdings","confirmed-canon-conflict","commercial-estate-boundary estate-expansion crownway-property-owned westwind-coastal-estate-owned",
     [ESTATE,"entities/mechanics/sovereign-commercial-and-naval-register.md"],"V1 polygon implied about 663.19 acres owned.","Draft ~280-acre parcel plus independent unpurchased envelope. Separate 60- and 120-acre insets.",
     "Boundary bearings, expansion seller, price and acquisition availability remain unknown."),
    ("evergreen-trail","holdings","design-improvement","evergreen-trail",
     ["entities/factions/sovereign-botanical-division.md"],"Rectangular abstraction did not capture the scenic trail.","Measured curved ~2.4 km loop and seven public stops within the owned parcel.",
     "Exact bearings, grades and research access controls remain under review."),
    ("dragon-retreat","holdings","confirmed-canon-conflict","dragon-friendship-retreat retreat-holdings-reference",
     ["entities/locations/dragon-friendship-retreat.md"],"Retreat was plotted as a holdings-diagram feature alone.","Place it in the secured estate context and provide a pavilion/terrace inset and holdings cross-reference.",
     "Terrace dimensions and capacity remain unmeasured."),
    ("arena-engineering","holdings","technical-geometry-error","ashvale-grand-arena arena-structure",
     ["entities/locations/ashvale-grand-arena.md"],"All obelisks and modules used uniform rings.","Identify 2 Phase VI and 6 combat obelisks; locate 24 spectator, 12 stabilization and 8 containment modules in distinct draft zones.",
     "Exact placement, capacities over existing certifications, and unrestricted combat suitability remain unverified."),
    ("worldroot-layers","worldroot","confirmed-canon-conflict","upper-currents vertical-upper-currents living-archive hall-of-continuance",
     ["entities/creatures/vaelzoryn.md","entities/mechanics/worldroot-transit.md",CLOSE],
     "Upper Currents had the lowest plotted Z.","Raise Upper Currents in schematic cross-section; keep specific region altitudes unresolved. Draw trunk, roots, floating regions, water descents, and a joint archival context.",
     "Actual Worldroot height, archive chamber hierarchy and unrestricted paths remain unknown."),
    ("frontier-gateways","realms","missing-historical-coverage","hollow-veil-boundary sovereign-frontier aetherion-grand-transit-city",
     ["entities/locations/sovereign-frontier.md","entities/locations/aetherion-grand-transit-city.md","entities/locations/elaris.md"],
     "Far-side distance constraints and seven gateway records were not structured.","Add ∼400 m original-outpost and ∼90 mile city relationships, Frontier facilities, and seven anonymous slots. Preserve the two verified gateways.",
     "Slot identities, prior and present operational status, distances as route lengths and gateway costs remain unknown."),
    ("eternal-barrier","celestial","technical-geometry-error","eternal-barrier dawnforge silent-convergence",
     ["entities/locations/eternal-barrier.md",CLOSE],"Node rings were centered on Dawnforge.","Create 42 individual engineering nodes in a distinct Eternal Barrier frame with the original lattice and Silent Convergence context.",
     "Schematic association and spacing convey no physical astronomical distances or new containment certification."),
    ("uncertainty","settlements","missing-historical-coverage","aethoria graylands briarfall-woods sevenfold-haven outer-silence",
     [OPEN,ARCHIVE],"Placement, existence and knowledge risked being conflated.","Keep independent status dimensions, unplaced features, and player-safe restricted-path handling.",
     "Known world extent, actual character knowledge and hidden locations must be established individually."),
    ("edition-preservation","regional","technical-geometry-error","vellorin",
     ["artwork/maps/year860-expanded-atlas-spec.md","maps/proposals/year860-worldforge-v1.json"],
     "V1 graphics remain valuable as an historical draft.","Generate separate v2 SVG, PNG and chat exports plus comparisons using revision-bound approvals.",
     "No revised placement has permanent approval."),
]
items=[dict(id=i,approvalGroup=g,classification=c,affectedFeatures=features.split(),historicalEvidence=src,
            v1Issue=issue,v2Resolution=resolution,remainingIssue=remaining,status="implemented-pending-review",
            permanentApproval=False) for i,g,c,features,src,issue,resolution,remaining in entries]
archival_routes=[dict(destination=ident,estimate=value,direction=heading,source=ARCHIVE,
                      classification="archival prospective estimates",routeAvailable=False)
                 for ident,value,heading in [
                     ("northern-vault-district","3–5 days","north"),("stoneveil-ranges","5–8 days","west"),
                     ("elderwood-forest","4–7 days","southwest"),("withered-vale","6–9 days","south"),
                     ("emberwastes","10–16 days","southwest"),("whiteglass-pass",None,"northern approaches")]]
itinerary=dict(sequence=["mount-vaelspire","caelthorne","westbridge"],reportedIntervalDays=7,
               includes=["travel","contracts","supplies","overnight rest"],pointToPointDuration=None,
               source="changes/chronicles/year853-day52.md")
unplaced=[]
import re
from worldforge import ROOT
geography=json.loads(re.search(r"```json\n(.*?)\n```",(ROOT/GEO).read_text(),re.S)[1])
indexed_locations={node["id"] for node in geography["nodes"]}
for ident,f in old["features"].items():
    if f["geometry"] is None:
        now=new["features"][ident]
        unplaced.append(dict(id=ident,indexedLocation=ident in indexed_locations,
            disposition="proposed placement" if now["geometry"] else "deliberately unplaced",
            mapId=now["properties"]["mapId"],parent=now["properties"].get("parentRegion"),
            sources=now["properties"]["sources"]))
lengths=[]
for ident,r in new["routes"].items():
    prior=old["routes"].get(ident,{})
    lengths.append(dict(id=ident,origin=r["origin"],destination=r["destination"],verification=r["status"],sources=r["sources"],
                        v1Kilometers=route_units(prior["geometry"]) if prior.get("geometry") else None,
                        v2Kilometers=route_units(r["geometry"]) if r["geometry"] else None,evidence=r["evidence"]))
record=dict(schemaVersion=1,revision=new["revision"],corrections=items,archivalRouteEvidence=archival_routes,
            westbridgeItinerary=itinerary,v1UnplacedDisposition=unplaced,routeComparison=lengths)
target=MAPS/"proposals/year860-worldforge-v2-reconciliation.json"
target.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n")
