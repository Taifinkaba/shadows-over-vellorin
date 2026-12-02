"""Build the metadata-only Worldforge V2.1 approval payload."""
import json
from pathlib import Path
import argparse

from worldforge import ROOT, ACTIVE_EDITION, load_atlas, revision

V2="year860-worldforge-v2"
CLOSE="changes/chronicles/year860-day365-eternal-legacy.md"
OPEN="entities/quests/year860-continuing-investigations.md"
EXPLORE="entities/mechanics/worldroot-celestial-exploration.md"
FRONTIER="changes/chronicles/year860-day60-worldroot-equilibrium.md"
ESTATE="entities/locations/therons-commercial-estate.md"
ACADEMY="entities/factions/dragon-slayer-academy.md"

SCOPES={
 "landmass":("Ready","Mainland, Tiravel and the 1 km/unit review frame.","Planetary extent, Aethoria and unnamed seas remain unresolved."),
 "borders":("Ready with landmass","Five realm polygons and administrative overlays.","The outline does not enact sovereignty or political events."),
 "settlements":("Ready for placement only","Reviewed mortal points and prospective settlement designs.","Historical visits require individual evidence; omitted coordinates remain unknown."),
 "terrain":("Ready with landmass","Mountains, forests, drainage and proposed basins.","Surveyed elevation and navigability remain open."),
 "transport":("Ready for alignment only","V2 road distances and directional geometry.","Current access and speed require separate evidence; historical discrepancies are preserved."),
 "regional":("Ready for local designs only","Existing partial and schematic local layouts. Tiravel attachment needs landmass as well.","No implicit calibrated attachment or completeness."),
 "holdings":("Ready","Internal estate plans, acreage, trail and arena engineering placement.","No acquisition, construction or new operational certification."),
 "worldroot":("Ready as schematic","Upper Currents and proposed internal schematic layout.","No measured height or new traversal."),
 "realms":("Ready as schematic","Realm diagrams and qualified historical relationships.","No new authenticated destinations, operations or costs."),
 "celestial":("Ready as schematic","Celestial and Eternal Barrier engineering arrangement.","No physical astronomical scale or new barrier capability."),
}


def build():
    old=load_atlas(True,edition=V2)
    historical={}
    def record(ids,status,visit,source,qualifier,exploration="unverified"):
        for ident in ids.split():
            assert ident in old["features"],ident
            historical[ident]=dict(discoveryStatus=status,visitStatus=visit,explorationStatus=exploration,
                discoveryEvidence=[dict(source=source,qualifier=qualifier)])
    record("ashvale-grand-arena","discovered","currently-occupied",CLOSE,"The closing scene places Theron at the arena.")
    record("therons-commercial-estate","discovered","historically-visited",CLOSE,"Theron returned to the Commercial Estate on Day 166.")
    record("greyhaven-valley dsi-in-greyhaven","discovered","historically-visited",CLOSE,
        "The Days 168–175 account records a separate DSI Academy visit in Greyhaven Valley.")
    for ident,source,qualifier in [
        ("tiravel","entities/locations/tiravel.md","Described as a visited island territory with established maritime commerce."),
        ("first-citadel","entities/locations/first-citadel.md","Entered through authorized civic and covenant procedures."),
        ("equilibrium-sanctuary",CLOSE,"The Day 60 opening checkpoint places Theron here."),
        ("apex-base",CLOSE,"Party established the temporary base with Orathen’s consent."),
        ("worldroot",CLOSE,"Chronicle explicitly records Theron returning to Worldroot."),
        ("caelthorne","changes/chronicles/year853-day52.md","Westbridge expedition travelled via Caelthorne."),
        ("westbridge","changes/chronicles/year853-day52.md","Westbridge expedition reached and worked in the city."),
        ("mirror-repository","changes/chronicles/year853-day52.md","The Westbridge party located and accessed the Mirror Repository."),
        ("mount-vaelspire","changes/chronicles/year853-day52.md","The expedition departed the Mount Vaelspire/Hollow Veil area."),
        ("hollow-veil","changes/chronicles/year853-day52.md","The expedition began at Hollow Veil before descending toward Caelthorne."),
        ("sovereign-frontier",FRONTIER,"Expedition established the far-side outpost and later developed the Frontier."),
        ("aetherion-grand-transit-city",FRONTIER,"Expedition reached and recorded Grand Transit City and its gateways."),
        ("aetherion",FRONTIER,"The expedition reached the Aetherion city and worked with its people."),
        ("ashvale-estate","changes/chronicles/year848-day156-end-session.md","The checkpoint places Theron in the Ashvale Estate family sitting room."),
        ("ashvale-lodge","changes/chronicles/year857-day173-sovereign-confluence.md","The closing checkpoint places Theron at Ashvale Lodge."),
    ]:
        record(ident,"discovered","historically-visited",source,qualifier)
    record("blackwater-exchange","historically-known","unknown","changes/chronicles/year853-day52.md",
        "Authorized investigation examined Exchange records; this entry does not assert a personal site visit.")
    record("mirror-repository","partially-explored","historically-visited","changes/chronicles/year853-day52.md",
        "Central Archive and Examination Chamber were explored. Further vault work required later authorization.","partially-explored")
    record("eastrun briarfall-crossing","historically-known","unknown","entities/locations/route-eastrun-briarfall.md",
        "The historical foot route joins these places; the route owner does not establish Theron’s personal visit.")
    record("blackthorn-north-waystation brackenford","historically-known","unknown","entities/locations/route-waystation-brackenford.md",
        "Historical northern-road leg recorded; personal visit not established by the route duration.")
    record("briarstone-cottage","historically-known","unknown","entities/locations/briarstone-cottage.md",
        "House Ashvale title and settlement context are recorded independently of a visit.")
    record("blackthorn-watch","historically-known","unknown","entities/locations/blackthorn-watch.md",
        "The fortified site is recorded; preserve separate identity from the North Waystation.")
    record("mount-elarion hollow-first-hour","discovered","unknown","changes/chronicles/year847-day472-first-hour.md",
        "Hollow of the First Hour was located beneath Mount Elarion. Recognition does not establish a full survey.")
    record("dragon-friendship-retreat worldroot-grove eternal-orchard evergreen-trail godforge healing-springs celestial-observatory",
        "historically-known","unknown",ESTATE,"The estate owner records the facility or program; no surveyed outline or current visit is inferred.")
    record("sovereign-vault","historically-known","unknown","entities/locations/sovereign-vault.md",
        "The constructed vault is established independently of the proposed footprint.")
    record("skyfleet-hangars sovereign-celestial-ark","historically-known","not-applicable",ESTATE,
        "The skyfleet and Ark are recorded; the draft hangar siting is a separate design.")
    record("primordial-forge ancestral-dragon-grounds forbidden-canopy","discovered","unknown",FRONTIER,
        "Registered as discovered destinations; preservation of the owner’s exploration limits.")
    record("crystalroot-basin everlasting-gardens citadel-departure-station primordial-wildlands",
        "historically-known","unknown",EXPLORE,"Listed in the Worldroot exploration register; personal visit or survey is not separately certified.")
    record("living-archive hall-of-continuance","discovered","unknown",CLOSE,
        "Both features were discovered. Actual chamber boundaries and recorded personal entry remain unresolved.")
    record("upper-currents","historically-known","known-remotely","entities/creatures/vaelzoryn.md",
        "Vaelzoryn’s upper Worldroot dwelling context is established; no full exploration follows.")
    record("elaris elarian-enclave","historically-known","unknown","entities/locations/elaris.md",
        "Verified gateway and Elarian contact establish knowledge; access does not by itself prove a personal visit.")
    record("verdant-refuge","historically-known","known-remotely",OPEN,"Peaceful contact established; exchange pending.")
    record("ivory-expanse","partially-explored","unknown",OPEN,"Preservation sanctuary and repositories remain under assessment.","partially-explored")
    record("sevenfold-haven","historically-known","never-visited",OPEN,"Authentication 4/7; full access not established.")
    record("crystal-ring-system celestial-fauna-migration ancient-celestial-structure astral-archive maternal-resonance-current empty-expanse shattered-crown starbloom-gardens dawnforge veiled-observatory",
        "historically-known","unknown",EXPLORE,"Listed celestial landmark or phenomenon. Personal landing and precise astronomical location remain unverified.")
    record("silent-convergence","discovered","unknown",CLOSE,"Chronicle records locating Silent Convergence.")
    record("eternal-barrier","historically-known","not-applicable",CLOSE,"Barrier development and containment trials are recorded independently of geographical survey.")
    record("outer-silence","historically-known","known-remotely",CLOSE,"Outer Silence was identified; the threat origin or bounds were not surveyed.")
    record("dunmere hearthford red-quarry whiteglass-outpost","unverified","unknown",
        "archive/legacy-modules/world/03-3-world-map-and-regions.md","Historical prospective settlement design, without a played visit.")
    for ident,f in old["features"].items():
        p=f["properties"]
        if p.get("engineeringGroup"):
            record(ident,"historically-known","not-applicable",p["sources"][0],
                "Established engineering group count. Individual placement remains proposed.","not-applicable")

    detailed={"vellorin","therons-commercial-estate","ashvale-grand-arena"}
    schematic={"holdings","worldroot","worldroot-vertical","worldroot-archives","realm-network","celestial-frontier",
        "aetherion","elaris","verdant-refuge","ivory-expanse","eternal-barrier","silent-convergence","crystal-ring-system",
        "dawnforge","astral-archive","veiled-observatory","starbloom-gardens","sovereign-frontier"}
    containment={"dsi-academy","dragon-friendship-retreat","ashvale-grand-arena","godforge","celestial-observatory","botanical-division"}
    independent={"worldroot","aetherion","elaris","verdant-refuge","ivory-expanse","celestial-frontier"}
    limitations={
        "ashvale-estate":"Family estate is established. Measured footprint and layout remain unresolved.",
        "ashvale-lodge":"Three proposed planning marks. Building dimensions and circulation remain unresolved.",
        "briarstone-cottage":"Title and Brackenford context are established. Site footprint unplaced.",
        "aetherion-grand-transit-city":"Seven identified but unplaced slots. Floor plan and slot-to-destination assignment remain unresolved.",
        "dsi-academy":"Partial measured-frame planning only. Program and Greyhaven containment are distinct from survey or property title.",
        "worldroot":"Schematic tree and floating regions; no inherited mortal scale or measured elevation.",
        "eternal-barrier":"Schematic engineering geometry; forty-two nodes with proposed spacing and no astronomical scale.",
        "vellorin":"Detailed regional draft; incomplete planet, unverified exact borders, and no new survey.",
        "therons-commercial-estate":"Detailed local master plan; 280 acres established, bearings pending, no calibrated world attachment.",
        "ashvale-grand-arena":"Detailed engineering draft; geometry gives no new capacity or magical certification.",
        "tiravel":"Local draft inherits the proposal scale. Parent anchor takes effect only when Regional and Landmass are both approved.",
    }
    maps={}
    for mid,meta in old["maps"].items():
        members=[f for f in old["features"].values() if f["properties"]["mapId"]==mid]
        placed=sum(f["geometry"] is not None for f in members)
        completeness="unplaced" if not placed else "detailed" if mid in detailed else "schematic" if mid in schematic else "partial"
        relationship=("calibrated-physical-attachment" if mid=="tiravel" else "physical-containment" if mid in containment
            else "independent-realm" if mid in independent else "contextual-association" if meta["parent"] else "independent-frame")
        maps[mid]=dict(completenessStatus=completeness,placedFeatureCount=placed,unplacedFeatureCount=len(members)-placed,
            relationshipType=relationship,coverageDescription=limitations.get(mid,
               "Partial contextual design. Exact footprint, operational access and any parent map calibration remain unverified."),
            lastReviewedEra=old["era"])
    maps["tiravel"]["parentAttachment"]={"requires":["regional","landmass"],
        "transform":{"parentPoint":[1180,390],"localPoint":[0,0],"ratio":1}}
    inputs=["maps/catalog.json","maps/proposals/year860-worldforge-v2.json","scripts/worldforge.py",
            "scripts/approve_geography.py","maps/schemas/approval.schema.json"]
    return dict(id=ACTIVE_EDITION,schemaVersion=1,era=old["era"],baseEdition=V2,
        inputs={src:revision(ROOT/src) for src in inputs},historicalMetadata=historical,mapMetadata=maps,
        approvalScopes={key:dict(recommendation=a,scope=b,limits=c) for key,(a,b,c) in SCOPES.items()})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(build(),indent=2,ensure_ascii=False)+"\n")
