---
id: world-geography
type: mechanics
status: canon
visibility: gm-reference
source_refs:
- changes/chronicles/year862-days062-117-mind-behind-the-mask.md
- changes/chronicles/year862-day61-hidden-treasures.md
- changes/chronicles/year861-days001-078-wandering-bard.md
- changes/chronicles/year861-days079-102-wandering-bard.md
- changes/chronicles/year860-day60-worldroot-equilibrium.md
- changes/chronicles/year859-day74-beyond-the-veil.md
- changes/chronicles/year857-day173-sovereign-confluence.md
- changes/chronicles/year853-day145-reconciliation.md
- changes/chronicles/year853-day52.md
- changes/chronicles/year852-day1-end-session.md
- changes/chronicles/year851-day160-end-session.md
- changes/chronicles/year848-suncrest262-end-session.md
- changes/chronicles/phase2-01-geography-approval.md
- changes/chronicles/world-geography-travel-design.md
- archive/legacy-modules/codex/04-system-4-geography-travel-atlas.md
- archive/legacy-modules/world/03-3-world-map-and-regions.md
- entities/locations/brackenford.md
- entities/locations/hollow-first-hour.md
- entities/locations/hollow-veil.md
- changes/chronicles/phase2-02-settlement-approval.md
- changes/chronicles/year862-days302-318-session-vi.md
---

## Year 860 Day 60 adoption

The [expedition register](hollow-veil-expedition-register.md) and [Worldroot transit](worldroot-transit.md) distinguish surveyed sites, authenticated gateways and unexplored destinations.

## Earlier and standing records

## Year 859 Day 74 adoption

Hollow Veil Boundary is a played site at Mount Vaelspire.

## Earlier and standing records

## Year 857 Day 173 current record

New surveyed locations are indexed. Unestablished distances and routes remain unverified.

## Earlier and standing records

## Year 853 Day 145 reconciliation

Four newly played locations are indexed. Exact routes and parent geography remain unverified.

## Earlier and standing records

# Geographic hierarchy and location directory

This directory is an authoritative routing/classification record, not approval of every node or edge. CONFIRMED CANON classifies established identity only, not every archived description. Empty parents mean UNKNOWN placement. A proposed parent edge never inherits canon from either endpoint. No exact coordinates or new borders.

Hierarchy supports continent → territory/nation → region/province → city/town/village/hamlet → property/site. Missing layers stay absent. APPROVED DESIGN distinguishes player-approved fictional geography from historical observations; it does not certify current conditions or Theron’s knowledge. Realm nodes use kind territory. Elyndor and Frostmarch now have approved realm identities. Province, hamlet and entrance detail can be added only with sources. Existing dungeon sites have no newly surveyed entrance coordinates.

The following single JSON block owns directory membership and containment edges. Location entities own site facts; route entities own road data. All existing location IDs are reused. Greyhaven Mill/Valley and the two Hollows remain distinct; the hidden woodland lodge has no asserted identity with Ashvale Lodge. Known Brackenford streets/services remain in Brackenford, not duplicated as new settlements.

```json
{
  "schema_version": 1,
  "nodes": [
    {
      "id": "therons-commercial-estate",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ashvale-grand-arena",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "therons-commercial-estate",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year851-day160-end-session.md"
          ]
        }
      ]
    },
    {
      "id": "dragon-friendship-retreat",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "therons-commercial-estate",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year851-day160-end-session.md"
          ]
        }
      ]
    },
    {
      "id": "ashvale-estate",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "blackthorn-watch",
      "kind": "watch-station",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "mount-vaelspire",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "greyhaven-mill",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "eastrun",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "briarfall-crossing",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "caelthorne",
      "kind": "city",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "valedorn",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "ninth-vault",
      "kind": "dungeon-site",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "mirror-foundation",
      "kind": "dungeon-site",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "frostspire-peaks",
      "kind": "wilderness",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "hollow-veil",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "mount-vaelspire",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "entities/locations/hollow-veil.md"
          ]
        }
      ]
    },
    {
      "id": "ashvale-lodge",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northern-freight-enclosure",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "greyhaven-valley",
      "kind": "region",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "hollow-first-hour",
      "kind": "dungeon-site",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "mount-elarion",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "entities/locations/hollow-first-hour.md"
          ]
        }
      ]
    },
    {
      "id": "north-return-house",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "briarstone-cottage",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "brackenford",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "entities/locations/brackenford.md"
          ]
        }
      ]
    },
    {
      "id": "brackenford",
      "kind": "village",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "northern-marches",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "entities/locations/brackenford.md"
          ]
        }
      ]
    },
    {
      "id": "aethoria",
      "kind": "continent",
      "classification": "PROPOSED",
      "parents": []
    },
    {
      "id": "vellorin",
      "kind": "territory",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "aethoria",
          "classification": "PROPOSED",
          "source_refs": [
            "changes/chronicles/world-geography-travel-design.md"
          ]
        }
      ]
    },
    {
      "id": "northern-marches",
      "kind": "region",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "vellorin",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "entities/locations/brackenford.md"
          ]
        }
      ]
    },
    {
      "id": "blackthorn-north-waystation",
      "kind": "watch-station",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ironhollow-hold",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "ironhollow-holds",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "rivermere",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "rivermere-league",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "elyndor",
      "kind": "territory",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "frostmarch",
      "kind": "territory",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "mount-elarion",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "seven-bells-witness-entry",
      "kind": "dungeon-entrance",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "valedorn",
      "kind": "territory",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "ironhollow-holds",
      "kind": "territory",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "rivermere-league",
      "kind": "territory",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-01-geography-approval.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook",
      "kind": "village",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-02-settlement-approval.md"
          ]
        }
      ]
    },
    {
      "id": "stoneford",
      "kind": "settlement",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-02-settlement-approval.md"
          ]
        }
      ]
    },
    {
      "id": "southbank-landing",
      "kind": "settlement",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-02-settlement-approval.md"
          ]
        }
      ]
    },
    {
      "id": "windmere",
      "kind": "village",
      "classification": "APPROVED DESIGN",
      "parents": [
        {
          "id": "vellorin",
          "classification": "APPROVED DESIGN",
          "source_refs": [
            "changes/chronicles/phase2-02-settlement-approval.md"
          ]
        }
      ]
    },
    {
      "id": "forgotten-watchpost",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "sovereign-vault",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "ashvale-lodge",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year848-suncrest262-end-session.md"
          ]
        }
      ]
    },
    {
      "id": "observatory-of-first-light",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "gardens-of-ilyssara",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "thunderwake-cliffs",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "elderbloom-hollow",
      "kind": "wilderness",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "westbridge",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "blackwater-exchange",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "westbridge",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year853-day52.md"
          ]
        }
      ]
    },
    {
      "id": "mirror-repository",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "westbridge",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year853-day52.md"
          ]
        }
      ]
    },
    {
      "id": "ancient-dragon-instruction-grounds",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "greywatch-relay-station",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northwatch-crossing",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northern-custodial-annex",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "restricted-index-repository",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "tiravel",
      "kind": "territory",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northern-highlands",
      "kind": "region",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northern-archival-station",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "three-pillars-valley",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "northern-protected-crossing",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "stormspire-peaks",
      "kind": "region",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "stormspire-ward-station",
      "kind": "watch-station",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "stormspire-peaks",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year857-day173-sovereign-confluence.md"
          ]
        }
      ]
    },
    {
      "id": "rootward-settlement",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ancient-rootward-observatory",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "elderwood-basin",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "deepstone-sanctuary",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ancient-travelers-terrace",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "aereth",
      "kind": "territory",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "vaelcrest",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "windscar-crossing",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "suspended-sanctuary",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "aereth",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year857-day173-sovereign-confluence.md"
          ]
        }
      ]
    },
    {
      "id": "highwind-plateau",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "nareth",
      "kind": "territory",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "lake-veyl",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "nareth",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year857-day173-sovereign-confluence.md"
          ]
        }
      ]
    },
    {
      "id": "velshore",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "lake-veyl-island-sanctuary",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lake-veyl",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year857-day173-sovereign-confluence.md"
          ]
        }
      ]
    },
    {
      "id": "umbral-hollow",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "crownway-property",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "westwind-coastal-estate",
      "kind": "property",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "hollow-veil-boundary",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "hollow-veil",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year859-day74-beyond-the-veil.md"
          ]
        }
      ]
    },
    {
      "id": "worldroot",
      "kind": "realm",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "equilibrium-sanctuary",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "worldroot",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "sovereign-frontier",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "aetherion-institute",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "aetherion",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "aetherion-grand-transit-city",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "aetherion",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "elaris",
      "kind": "realm",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "first-citadel",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "worldroot",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "primordial-forge",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "worldroot",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "ancestral-dragon-grounds",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "worldroot",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "forbidden-canopy",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "worldroot",
          "classification": "CONFIRMED CANON",
          "source_refs": [
            "changes/chronicles/year860-day60-worldroot-equilibrium.md"
          ]
        }
      ]
    },
    {
      "id": "aetherion",
      "kind": "realm",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "silent-stars-sanctuary",
      "kind": "sanctuary",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "eternal-barrier",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "crystalroot-basin",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "everlasting-gardens",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "citadel-departure-station",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "primordial-wildlands",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "crystal-ring-system",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ancient-celestial-structure",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "maternal-resonance-current",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "empty-expanse",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "silent-convergence",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "shattered-crown",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "starbloom-gardens",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "dawnforge",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "veiled-observatory",
      "kind": "unknown",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "willowbrook",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "briarford",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "alderwick",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "reedmere",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "lanterns-refuge",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lake-aldermere",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "hawthorn",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "bramblehaven",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "whispering-woods",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "hollowfang",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "rivergate",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "sunken-bell-tower",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "forgotten-tollhouse",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "lockhaven",
      "kind": "settlement",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "lockhaven-turning-wheel-inn",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-copperwheel-workshop",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-ink-timber-printing-house",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-quiet-oar-tavern",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-canal-gardens",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-southern-sluice",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-abandoned-waterworks",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-northern-mill-district",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-freight-docks",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lockhaven-eastern-maintenance-channel",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lockhaven",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-honeycomb-hearth-inn",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-honeyroot-gardens",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-eastern-woodland-trail",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-outlying-hive-gardens",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-ravine-rescue-site",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "silverbrook-eastern-woodland-track",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "silverbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days079-102-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "copper-kettle",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "willowbrook",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "stone-tankard",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "briarford",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "lake-aldermere",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "watchers-isle",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "lake-aldermere",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "rootbound-passage",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "whispering-woods",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "chamber-of-voices",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "rootbound-passage",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "door-of-remembrance",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "rootbound-passage",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "rivergate-abandoned-net-shed",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "rivergate",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year861-days001-078-wandering-bard.md"
          ]
        }
      ]
    },
    {
      "id": "chandlers-house",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "hollow-exchange",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "blackbriar-freight",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "orveth-malrec-laboratory",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "caelthorne-abandoned-toll-station",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "south-gate-market",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "caelthorne-weavers-lane",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "south-gate-communal-garden",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-day61-hidden-treasures.md"
          ]
        }
      ]
    },
    {
      "id": "greyhook-quarry",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "broken-lantern-depot",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "red-fen-encampment",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ashen-mill",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "old-bellfoundry",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "mourning-crypt",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "the-gentle-bloom",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "thornroot-family-farm",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "greenhollow",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
          ]
        }
      ]
    },
    {
      "id": "greenhollow",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "ashwood-crossing",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "timberbrook",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "hollow-iron-mines",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "broken-spire",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "gilded-vault-trading-complex",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "south-gate-freight-storehouse",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
          ]
        }
      ]
    },
    {
      "id": "old-lantern-artisan-workshop",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
          ]
        }
      ]
    },
    {
      "id": "willow-lane-townhouse",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": [
        {
          "id": "caelthorne",
          "classification": "OBSERVED IN PLAY",
          "source_refs": [
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
          ]
        }
      ]
    },
    {
      "id": "silent-observatory",
      "kind": "landmark",
      "classification": "CONFIRMED CANON",
      "parents": []
    },
    {
      "id": "unidentified-ancient-installation",
      "kind": "dungeon-site",
      "classification": "CONFIRMED CANON",
      "parents": []
    }
  ]
}
```

## Year 861 · Wandering geography

- [`year-861-travel-observations`](/entities/mechanics/year-861-travel-observations.md)
