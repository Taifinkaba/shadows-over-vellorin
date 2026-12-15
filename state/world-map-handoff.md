# World map handoff — Year 860 close

The original [four-plate atlas](../artwork/maps/year860-expanded-atlas-spec.md), [label and connection registry](../artwork/maps/year860-expanded-atlas-label-registry.json), and [implementation notes](../artwork/maps/year860-expanded-atlas-notes.md) document the historical illustrated edition.

Theron’s map marker is at Ashvale Grand Arena within Theron’s Commercial Estate, **Year 860 Day 365, 23:58, ENDED**. The arena star represents the closing snapshot. The original painted plates are conceptual. The active Worldforge atlas supplies scale for its calibrated frames. Read the [campaign checkpoint](checkpoint.json), [continuation handoff](next-chat-handoff.md), and [verification queue](open-verifications.md) before interpreting an unplaced label or resuming action.

Source authority stays with the [geography directory](../entities/mechanics/world-geography.md), [route owners](../entities/mechanics/travel-routes.md), and the relevant location or exploration record. Map visibility grants no in-world discovery, ownership, passage or timing.

## Active edition — Worldforge V2.1

All ten geographical design groups are permanently approved at the exact revision in the [approval record](../maps/approvals/year860-worldforge-v2.1-player-approved.json). Use the [effective chat index](../maps/exports/chat/year860-worldforge-v2.1/map-index.json), [approved plates](../maps/generated/v2.1/approved/README.md) and [current checkpoint](checkpoint.json). The [Worldforge guide](../maps/README.md) links the historical painted and draft editions.

Read one exported frame and its canonical owners before describing geography. Render actual coordinates in the frame’s own system, retain placement and completeness labels, and use the live checkpoint to place the current marker. Preserve unplaced locations and unmeasured schematic frames. Record newly played travel, surveys and discovery in their canonical owners before updating future atlas metadata.

Before narrating travel, query the endpoints by ID and verify direction, access, mode eligibility and conditions. `python scripts/calculate_travel.py route --from ID --to ID --mode walking --planning` gives approved alignment distances where available. Omit `--planning` to check the operational graph. Read-only queries leave the expedition clock and player resources unchanged.

## Living Atlas visual presentation

The player reviewed and accepted Living Atlas v1.0. Project Worldforge’s initial geographical and cartographic development is complete. Use **Royal Atlas** as the default campaign map presentation and retain the assigned themes for local and schematic frames. All twelve themes, permanent palettes, shared symbols, typography, label rules and responsive profiles remain part of the accepted visual baseline. See the [Living Atlas visual guide](../maps/cartography/README.md#player-acceptance-and-project-closeout).

Future expansion comes through campaign discoveries and authorized geographical proposals. Visual improvements are released as separately versioned cartographic editions.

Use the [generated file index](../maps/generated/cartography/v1.0/asset-index.json) for the exact SVG and PNG. For an interactive reconstruction, retrieve one frame with `python scripts/export_chat_map.py --cartography --map FRAME` and apply its shared symbols, labels and layer order. Open the Ashvale inset when world-scale names are crowded. Continue using the live checkpoint and keep decoration separate from geography and Theron’s knowledge.

## Year 861 played travel

[Wandering travel observations](/entities/mechanics/year-861-travel-observations.md) record played connections and observed times. The [current checkpoint](checkpoint.json) is on a local track outside Silverbrook. Visited locations are searchable in the geographic directory, with unsurveyed coordinates left unknown. Worldforge V2.1 and the Living Atlas retain their existing surveyed layers.

## Thornbridge · Year 862 Day 241

[Settlement and eleven sites](session3.json) under atlas. Roadhouse Mk II is at Stonebridge Stables. The Thorned Stag is the reserved dinner venue. The irrigation works are unresolved. The northern quarry is a possible destination. Eastern Road distances, coordinates, route geometry, Ordelain, Dunmarrow and underground connections need evidence before plotting.
