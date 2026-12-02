# Worldforge v2 geographical review

**Pending player review.** Campaign state remains Year 860 Day 365, 23:58, ENDED at Ashvale Grand Arena. The [proposal JSON](year860-worldforge-v2.json) is the exact approval payload. **SHA-256:** 518d10bc5025169f5eb5ea1027c63b9359a43e32518fb6b3a9f92de37ef89e59.

## A. Summary and map links

| Edition | Spatial features | Frames | Roads | Verified gateways | Annotations | Transport profiles |
|---|---:|---:|---:|---:|---:|---:|
| V1 | 180 | 16 | 22 | 2 | 5 | 12 |
| V2 | 403 | 51 | 23 | 2 | 5 | 12 |

The V2 overlay and its generated derivatives sit alongside the original catalog, v1 proposal, and painted atlas. The v1 Git blob remains c54c8e32d9dac041038dcc4ade80338c26e53ab1. [Full generated atlas](../generated/v2/) · [Chat map index](../exports/chat/year860-worldforge-v2/map-index-draft.json).

| Family | Maps |
|---|---|
| V2 four sheets | [Mortal](../generated/v2/worldforge-sheet-1.svg) · [Holdings](../generated/v2/worldforge-sheet-2.svg) · [Realm Network](../generated/v2/worldforge-sheet-3.svg) · [Celestial](../generated/v2/worldforge-sheet-4.svg) |
| V1 versus V2 | [Vellorin](../generated/v2/compare-vellorin.svg) · [Estate](../generated/v2/compare-estate.svg) · [Worldroot height](../generated/v2/compare-worldroot.svg) · [Barrier overview](../generated/v2/compare-barrier.svg) |
| Mortal layers | [Physical](../generated/v2/vellorin-physical.svg) · [Political](../generated/v2/vellorin-political.svg) · [Transport](../generated/v2/vellorin-transport.svg) · [Watersheds](../generated/v2/vellorin-watersheds.svg) · [Elevation](../generated/v2/vellorin-elevation.svg) · [Discovery](../generated/v2/vellorin-discovery.svg) · [Technical](../generated/v2/vellorin-technical.svg) · [Historical sites](../generated/v2/vellorin-historical-sites.svg) · [Tiravel](../generated/v2/tiravel.svg) |
| Regions and institutions | [Valedorn](../generated/v2/valedorn.svg) · [Ironhollow Holds](../generated/v2/ironhollow-holds.svg) · [Elyndor](../generated/v2/elyndor.svg) · [Frostmarch](../generated/v2/frostmarch.svg) · [Rivermere League](../generated/v2/rivermere-league.svg) · [Northern Marches](../generated/v2/northern-marches.svg) · [Greyhaven Valley](../generated/v2/greyhaven-valley.svg) · [DSI](../generated/v2/dsi-academy.svg) |
| Estate and engineering | [Ownership](../generated/v2/estate-ownership.svg) · [Expansion](../generated/v2/estate-expansion-overlay.svg) · [Trail](../generated/v2/evergreen-trail.svg) · [Retreat](../generated/v2/dragon-friendship-retreat.svg) · [Arena](../generated/v2/ashvale-grand-arena.svg) |
| Realms | [Worldroot](../generated/v2/worldroot.svg) · [Vertical](../generated/v2/worldroot-vertical.svg) · [Floating regions](../generated/v2/worldroot-floating-regions.svg) · [Frontier](../generated/v2/sovereign-frontier.svg) · [Grand Transit City](../generated/v2/aetherion-grand-transit-city.svg) · [Elaris](../generated/v2/elaris.svg) · [Verdant Refuge](../generated/v2/verdant-refuge.svg) · [Ivory Expanse](../generated/v2/ivory-expanse.svg) |
| Celestial | [Barrier engineering](../generated/v2/eternal-barrier.svg) · [Silent Convergence](../generated/v2/silent-convergence.svg) · [Ring System](../generated/v2/crystal-ring-system.svg) · [Astral Archive](../generated/v2/astral-archive.svg) · [Dawnforge](../generated/v2/dawnforge.svg) |

## B. Sixteen reconciliation results

| # | Correction | Result |
|---:|---|---|
| 1 | Tiravel | Independent island landmass with matching territory and a proposed maritime landing. Ports, settlement membership and sea tariffs remain unverified. |
| 2 | Scale | Retained 1,200 × 850 km known-region extent at 1 km/unit. Added ocean space eastward without rescaling the existing region. |
| 3 | Political topology | Preserved the five established realms and added northern administrative and eastern unresolved overlays. |
| 4 | Historical coverage | Imported archive-only regions, prospective settlements and dragon leads. Classified each formerly unplaced feature in the evidence register. |
| 5 | Terrain | Added Stoneveil uplands, Frostspire snowfields, volcanic terrain, Bracken drainage and tributary, and a separate draft Briarfall watercourse. |
| 6 | Roads | Reconciled example lengths and retained actual historical qualifiers. Retired competing shortcuts and added sourced historical segments for the Westbridge itinerary. |
| 7 | Local plans | Added regional, settlement and institutional insets. DSI remains separately in Greyhaven Valley. |
| 8 | Estate acreage | Proposed a 280-acre owned outline and distinct unpurchased expansion; Crownway and Westwind have separate 60- and 120-acre insets. |
| 9 | Evergreen Trail | Replaced the rectangle with a measured curved loop and seven public stops. The ~2.4 km established length and free general access stand. |
| 10 | Retreat | Positioned within the proposed owned boundary, with a local pavilion/terrace inset and holdings cross-reference. |
| 11 | Arena | Individually keyed two Phase VI test and six combat obelisks, with 24 spectator, 12 stabilization and eight containment modules. |
| 12 | Worldroot | Raised Upper Currents in the vertical draft and removed unsupported altitudes for other named sites. Added proposed branches, floating land, cascades and shared archival context. |
| 13 | Frontier and gateways | Structured qualified 400 m and 90 mile historical relationships, a developed Frontier frame and seven anonymous gateway slots. |
| 14 | Eternal Barrier | Moved the 42 nodes to their own engineering frame. Dawnforge stays separate and Silent Convergence retains a qualified association. |
| 15 | Uncertainty | Separate existence, placement, discovery, ownership, verification and visibility. Review data gives no in-world discovery. |
| 16 | Edition preservation | Original art and v1 assets retained. Generated V2 maps, PNGs, comparison plates and chat data separately. |

[Historical evidence, per-feature unplaced disposition and remaining issues](year860-worldforge-v2-reconciliation.json).

## C. Mortal geography

The canvas is **1,530 × 850 units** at the same 1 km/unit draft scale. Coordinates within the original 1,200 × 850 km known region retain their spatial frame. Tiravel is **46,595.5 draft km²**. Aereth, Vaelcrest, Nareth and Velshore retain mainland draft locations with no inferred island membership. Caelthorne, Ironhollow Hold and Rivermere remain within their established territorial contexts. Northern Marches contains Brackenford, with no extra sovereignty implied. Northern Highlands remains administrative context.

Aethoria, the Western Sea’s precise naming and bounds, Graylands, the Briarfall Woods identity, and the relationship between Emberwastes and Ashen Marches remain unresolved. Watersheds show relative source-to-outlet order, with no calibrated elevation profile or certified navigability.

## D. Routes and evidence

| Leg | V1 km | V2 km | Evidence and comparison |
|---|---:|---:|---|
| Ashvale Estate → Eastrun | 6.73 | 7.40 | Slightly over two hours historically, mode unknown. About 1 h 51 min at draft walk speed. |
| Eastrun → Briarfall | 9.02 | 12.72 | About three hours walking historically. About 3 h 11 min modeled. |
| Waystation → Brackenford | 2.32 | 2.98 | About 35 wagon minutes historically; about 40 modeled. |
| Brackenford → Cottage | 0.60 | 0.60 | About eight historical walking minutes; about nine modeled. |
| Caelthorne → Ashvale Estate | 91.10 | 91.10 | Earlier prospective two wagon days; 2.53 modeled. |
| Caelthorne → Eastrun | 97.07 | 100.67 | Prospective 2–3 wagon days; 2.80 modeled. |
| Caelthorne → Briarfall | 105.41 | 105.41 | Prospective 1–2 wagon days; 2.93 modeled. Alignment and old assumptions remain open. |
| Caelthorne → Blackthorn Watch | 167.90 | 150.66 | Prospective 3–4 wagon days; 4.19 modeled. |
| Caelthorne → Ironhollow Hold | 261.42 | 201.89 | Prospective 4–6 wagon days; 5.61 modeled. |
| Caelthorne → Rivermere | 227.40 | 199.36 | Prospective 3–5 wagon days; 5.54 modeled. |
| Caelthorne → Frostspire Peaks | 295.03 | 295.03 | Prospective 7–12 wagon days; 8.20 modeled. |
| Vaelspire → Caelthorne → Westbridge | — | 249.64 + 117.16 | Seven days included travel, contracts, supplies and rest. Exact movement time remains unknown. |

Draft profiles use 4 km/h walking and 4.5 km/h wagon with eight moving hours per day. The comparison uses movement days. Historical verification, planning geometry and current access remain distinct. Earlier directional evidence and non-routable historical relationships are retained in the [register](year860-worldforge-v2-reconciliation.json).

The DSI planning program reflects the last recorded institution report of 144 students, 109 Guild adventurers and 13 initiated Dragon Slayers. This is historical enrollment rather than current occupancy or residence. The campus plan assigns draft functions without attaching the Ancient Dragon Instruction Grounds. [Academy record](../../entities/factions/dragon-slayer-academy.md)

## E. Estate and acreage

The **2,200 × 1,600 m** frame is a viewport. The owned outline encloses **1,133,119.798 m²** or **280 acres**, with 0.01% area tolerance. The independently styled **610,400 m²** envelope is about **150.83 draft acres** of unpurchased context. V1’s **2,683,850 m²** outline remains in the comparison. Established commercial land totals **280 + 60 + 120 = 460 acres**. No acquisition, cost, relocation or change to estate operations is recorded.

All mapped existing facilities fit the owned proposal. The curved trail has seven public stops and separates research access. The Retreat’s exact terrace capacity remains uncertain. Arena engineering shows the obelisks, functional module groups, medical access, evacuation, emergency protection and distinct outdoor grounds. Existing capacity and certification limits continue to govern all use. The established engineering reference is 2,400,000 MP operating reserve, 600,000 MP emergency reserve and 120,000 MP/hour ambient recharge, with 55% component volume reduction and sixfold regulator throughput. [Arena record](../../entities/locations/ashvale-grand-arena.md)

## F. Worldroot and other realms

V1 put Upper Currents at Z=220 below every other site. V2 proposes Z=825, above the proposed canopy and branch markers. Established named sites remain in top-view or archival frames without imposed elevations. Living Archive and Hall of Continuance share a discovery context; exact structure and chamber relationships are unresolved.

The original Frontier outpost was approximately 400 m beyond the boundary. Grand Transit City was found about 90 miles farther beyond the Frontier. Those relations carry no surveyed speed or route geometry. Seven anonymous slots leave destination, authentication, direction, access, restoration and operation null. Aetherion–Elaris is the verified bidirectional gateway. Hollow Veil–Worldroot is outward only. Verdant Refuge was contacted, Ivory Expanse partly explored, and Sevenfold Haven remains at 4/7 without an interior.

## G. Celestial geometry

The v1 node arrays used Dawnforge’s center. V2 gives Eternal Barrier a separate schematic engineering view with **6 primary, 12 secondary and 24 outer nodes**, plus original lattice, monitoring, and emergency isolation. Spacing, shapes and exact connections are proposals. The Silent Convergence association conveys no physical distance. Outer Silence remains unresolved and the Unmaking Presence stays an annotation.

## H. Approval checklist

- [ ] Landmass — known region scale, coastline and Tiravel.
- [ ] Borders — political and administrative geometry; requires landmass.
- [ ] Settlements — mortal place coordinates; requires landmass.
- [ ] Terrain — physical layers; requires landmass.
- [ ] Transport — physical alignments; requires settlements and landmass.
- [ ] Regional — local maps and DSI.
- [ ] Holdings — estate acreage, expansion and engineering drawings.
- [ ] Worldroot — independent schematic bounds, regions and placement.
- [ ] Realms — Frontier, far-side maps and connections.
- [ ] Celestial — local insets and Barrier layout.

Use the exact proposal SHA-256 above. Independent approvals may be applied where dependencies are met. A merge grants no permanent placement approval. [Workflow](../README.md)
