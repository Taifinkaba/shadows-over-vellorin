# Year 860 Worldforge geographical review

**Decision pending.** No group is initially approved. This draft was prepared outside campaign time at the Year 860 Day 365, 23:58 closing checkpoint. The complete machine-readable geometry, point placements and editable routes live in the [proposal](year860-worldforge-v1.json). Approval requests are bound to the proposal SHA-256, printed by `sha256sum maps/proposals/year860-worldforge-v1.json` and included in viewer exports.

## Open the maps

| Plate or inset | SVG | PNG |
|---|---|---|
| I · Vellorin overview | [SVG](../generated/worldforge-sheet-1.svg) | [PNG](../generated/worldforge-sheet-1.png) |
| II · Commercial Estate | [SVG](../generated/worldforge-sheet-2.svg) | [PNG](../generated/worldforge-sheet-2.png) |
| III · Realm Network | [SVG](../generated/worldforge-sheet-3.svg) | [PNG](../generated/worldforge-sheet-3.png) |
| IV · Celestial Frontier | [SVG](../generated/worldforge-sheet-4.svg) | [PNG](../generated/worldforge-sheet-4.png) |
| Vellorin physical | [SVG](../generated/vellorin-physical.svg) | [PNG](../generated/vellorin-physical.png) |
| Vellorin political | [SVG](../generated/vellorin-political.svg) | [PNG](../generated/vellorin-political.png) |
| Vellorin transport | [SVG](../generated/vellorin-transport.svg) | [PNG](../generated/vellorin-transport.png) |
| Vellorin discovery and technical | [Discovery SVG](../generated/vellorin-discovery.svg) · [Technical SVG](../generated/vellorin-technical.svg) | |
| Regional and institutional | [Valedorn](../generated/valedorn.svg) · [Greyhaven Valley](../generated/greyhaven-valley.svg) · [DSI Academy](../generated/dsi-academy.svg) | |
| Sovereign and family holdings | [Holdings](../generated/holdings.svg) · [Family estate, unplaced](../generated/ashvale-estate.svg) · [Ashvale Lodge](../generated/ashvale-lodge.svg) | |
| Worldroot | [Overview](../generated/worldroot.svg) · [Vertical cross-section](../generated/worldroot-vertical.svg) | [Overview PNG](../generated/worldroot.png) |
| Independent realms | [Aetherion](../generated/aetherion.svg) · [Elaris](../generated/elaris.svg) · [Verdant Refuge](../generated/verdant-refuge.svg) · [Ivory Expanse](../generated/ivory-expanse.svg) | |

The previous illustrated edition is available from the local viewer or the [original atlas spec](../../artwork/maps/year860-expanded-atlas-spec.md). The older Year 848 illustration was unavailable in the repository. The [archived regional design](../../archive/legacy-modules/world/03-3-world-map-and-regions.md) and [Phase 2 map](../../docs/phase2-geography-map-spec.md) inform the placement rationale.

## Mortal world and scales

The proposed geographic bounding frame is **1,200 × 850 units at 1 km per unit**, equivalent to **1,200 × 850 km** for draft comparisons. The frame includes water margins. The proposed shoreline does not delimit Aethoria. Caelthorne anchors a western-central political layout, with Eastrun east, Ironhollow Hold west, Rivermere south, and the northern routes leading toward the mountain belt. A larger easterly space accommodates Tiravel without assigning the surrounding gap. Broad shoreline shape, unmarked islands and water gaps remain subject to review. The proposed Bracken River crosses Brackenford and descends toward the western shore. The draft carries no surveyed elevation raster or water-flow elevations. Lake Veyl and its island sanctuary stay together. Unnamed margins remain unnamed.

| Territory | Proposed polygon area in km² | Capital or anchor | Kinship, borders and gaps |
|---|---:|---|---|
| Valedorn | 82,617.5 | Caelthorne, approved capital role | Draft common edges with Ironhollow Holds and Frostmarch. Open southern and eastern margins. |
| Ironhollow Holds | 49,381 | Ironhollow Hold, settlement anchor | Draft western realm. Shared eastern stretches with Valedorn. |
| Elyndor | 36,948.5 | Capital unplaced | Southwest woodland. Draft edge meets Rivermere League. |
| Rivermere League | 34,440 | Rivermere, settlement anchor | Southern river-oriented territory, with a proposed shared edge of Elyndor. |
| Frostmarch | 66,483 | Capital unplaced | Northern belt. The proposed map does not settle whether the named Frostspire Peaks define its borders. |
| Tiravel | 86,831 | Capital unplaced | Eastern draft extent. Unassigned space separates it from the western polygons. |

Areas are planar polygon calculations at the draft scale. Neither size nor exact borders are approved. Northern Marches and Northern Highlands remain records with unresolved boundaries. Northbound and western historical cues constrain the draft; they do not establish adjacent kingdom borders.

## Selected locations

| Location | Draft XY in Vellorin | Placement rationale |
|---|---|---|
| Caelthorne | 524, 401 | Valedorn capital and historical travel hub |
| Eastrun | 618, 421 | East of the capital, near the earlier family estate and Briarfall |
| Ashvale Estate | 613, 417 | Established family estate to Eastrun road |
| Ashvale Lodge | 610, 412 | Distinct from the family estate. Alignment is proposed. |
| Theron’s Commercial Estate | 633, 425 | Independent holding. No verified parent anchor or road. |
| Blackthorn Watch | 586, 250 | North-east of capital in the archival account. Distinct from the Waystation. |
| Brackenford | 589, 229 | Northern Marches. River and western-lane cottage context. |
| Greyhaven Valley | 655, 438 | DSI context. Its placement relative to Eastrun remains draft. |
| Ironhollow Hold | 270, 350 | Western mining and smithing direction. Anchor in the Holds. |
| Rivermere | 497, 626 | Southern river-trade anchor within the League. |
| Mount Vaelspire | 502, 160 | Northern mountain approach and Hollow Veil context. |

Use the viewer’s design-review search or the location CLI for every remaining point, local frame, source, known parent and nearby places. Coordinates are editorial proposals unless a future approval applies. Aethoria, the Graylands, Briarfall Woods and the Western Sea remain unplaced. Briarstone Guesthouse remains an unresolved name rather than a second cottage or confirmed alias.

## Travel comparison

Estimated movement below uses only the selected draft leg and the notes for its source. Wagon arithmetic assumes 4.5 km/h and 8 travel hours per day. Walk estimates use 4 km/h. The table reports movement hours rather than a promised arrival. The route engine can select a different complete path.

| Representative leg | Evidence carried into the registry | Draft comparison |
|---|---|---|
| Ashvale Estate → Eastrun | Historical, a little over two hours, mode unknown | 6.73 km. At 4 km/h about 1 h 41 min, under the historical lower bound. Review terrain, detour or historical conditions before approval. |
| Ashvale Estate → Ashvale Lodge | Corridor proposal, no measured distance | 6.08 km. At 4 km/h about 1 h 31 min. |
| Eastrun → Caelthorne | The opposing Caelthorne → Eastrun proposal records 2–3 laden wagon days. Reverse is a separate draft. | 96.10 km. About 21.4 movement hours by wagon, or 2.7 eight-hour movement days. |
| Caelthorne → Mount Vaelspire | Northern approach proposal, alignment unspecified | 242.50 km, about 53.9 wagon movement hours with the example profile. Mountain access remains unresolved. |
| Caelthorne → Blackthorn Watch | Earlier proposal gives 3–4 laden wagon days | 167.90 km on the curved design, about 37.3 movement hours, or 4.7 eight-hour days. The earlier proposal and this alignment differ. |
| Caelthorne → Frostmarch | Proposed region-level network connection | No endpoint pin or measurable length. A polygon is not an entry gate. |
| Caelthorne → Ironhollow Hold | Earlier proposal gives 4–6 laden wagon days | 261.42 km, 58.1 movement hours, or 7.3 eight-hour days. Review the planning assumptions. |
| Caelthorne → Rivermere | Earlier proposal gives 3–5 laden wagon days | 227.40 km, 50.5 movement hours, or 6.3 eight-hour days. Review the planning assumptions. |
| Eastrun → Greyhaven Valley | Connection proposal, no surveyed leg | 42.06 km, about 9.3 wagon movement hours. DSI sits in Greyhaven Valley, separate from the Mill and the estate. |
| Brackenford → Briarstone Cottage | Historical, approximately eight minutes walking from village center | About 0.60 km, approximately nine minutes at the draft walking speed. |

Historical times and exact qualifiers remain in the source owners. Additional route examples and approvals should reconcile differences without rewriting old durations. [Route registry](../../entities/mechanics/travel-routes.md)

## Property and realm review

- **Commercial Estate:** Physical draft frame 2,200 × 1,600 m at 1 m per unit. The arena mark is at (480, 410), with independent outdoor dragon grounds and proposed spectator services. Eight historical obelisks and forty-four upgraded modules are grouped schematically around the venue. Positions are design choices. The rectangular draft Evergreen Trail is 2,400 m and links the Grove, Orchard and visitor area in the proposed plan. The botanical research and Time Chamber facilities, utility and manufacturing zone, sanctuary, wyvern grounds and skyfleet hangars are independently indexed. The Ark's real berth remains unknown. The site boundary is a proposal. [Estate owner](../../entities/locations/therons-commercial-estate.md) · [Arena owner](../../entities/locations/ashvale-grand-arena.md) · [Evergreen Trail owner](../../entities/factions/sovereign-botanical-division.md)
- **Ashvale properties and DSI:** The earlier lodge has a 730 × 500 m draft frame. Exact family estate footprint remains unplaced. Greyhaven Valley and DSI have independent 1,600 × 1,000 m and 360 × 240 m draft frames. There is no calibrated transform from these insets to the mortal map.
- **Worldroot:** The overview uses a 1,060 × 700 schematic canvas. The vertical model uses the same XY range with a separate 0–900 Z range. The order of roots, levels and floating regions is a proposed diagram, without a measured height or path. The known outward transit has no unconditional return. [Transit owner](../../entities/mechanics/worldroot-transit.md)
- **Aetherion and Elaris:** Separate frames, with only the verified living gateway drawn as a bidirectional connection. The roughly 90-mile historical Frontier–Grand Transit City report remains evidence. No Aetherion scale is inferred from that report. [Grand Transit City](../../entities/locations/aetherion-grand-transit-city.md) · [Gateway evidence](../../entities/locations/elaris.md)
- **Diaspora:** Verdant Refuge has peaceful contact. Ivory Expanse has a partial preservation-sanctuary inset. Sevenfold Haven remains a network node with authentication 4/7 and no surveyed interior or verified itinerary. [Investigation owner](../../entities/quests/year860-continuing-investigations.md)
- **Celestial Frontier:** Schematic nodes only, with contextual character annotations and no physical distances. Six primary, twelve secondary and twenty-four outer Eternal Barrier nodes are represented with proposed spacing. Outer Silence remains unresolved and separate from Hollow Veil conclusions. The Unmaking Presence remains an annotation. [Eternal Barrier](../../entities/locations/eternal-barrier.md) · [Exploration register](../../entities/mechanics/worldroot-celestial-exploration.md)

## Independent approval requests

- [ ] `landmass` — Vellorin landmass, coast and draft physical scale.
- [ ] `borders` — Kingdom and regional polygons.
- [ ] `settlements` — Mortal locations and investigation-site placements.
- [ ] `terrain` — Rivers, water, forests and terrain polygons.
- [ ] `transport` — Road alignments. Route access and travel speed verification remain separate.
- [ ] `regional` — Valedorn, Greyhaven and DSI insets.
- [ ] `holdings` — Separate Ashvale identities and estate plans.
- [ ] `worldroot` — Realm overview and vertical arrangement.
- [ ] `realms` — Network and independent realm insets.
- [ ] `celestial` — Frontier schematic and proposed barrier-node layout.

Use the viewer to export requests for selected groups. Group signoff must identify the revision and come from the player. PR merge grants no spatial approval.
