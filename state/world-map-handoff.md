# World map handoff — Year 860 close

Use the [four-plate atlas](../artwork/maps/year860-expanded-atlas-spec.md) for cartographic presentation, the [label and connection registry](../artwork/maps/year860-expanded-atlas-label-registry.json) for transcription, and the [implementation notes](../artwork/maps/year860-expanded-atlas-notes.md) for the next revision. The [prompt package](../artwork/maps/year860-expanded-atlas-prompt.md) supports both four separate plates and a unified four-panel poster.

Theron’s map marker is at Ashvale Grand Arena within Theron’s Commercial Estate, **Year 860 Day 365, 23:58, ENDED**. The arena star represents the closing snapshot. The original painted plates are conceptual. The active Worldforge atlas supplies scale for its calibrated frames. Read the [campaign checkpoint](checkpoint.json), [continuation handoff](next-chat-handoff.md), and [verification queue](open-verifications.md) before interpreting an unplaced label or resuming action.

Source authority stays with the [geography directory](../entities/mechanics/world-geography.md), [route owners](../entities/mechanics/travel-routes.md), and the relevant location or exploration record. Map visibility grants no in-world discovery, ownership, passage or timing.

## Active edition — Worldforge V2.1

All ten geographical design groups are permanently approved at the exact revision in the [approval record](../maps/approvals/year860-worldforge-v2.1-player-approved.json). Use the [effective chat index](../maps/exports/chat/year860-worldforge-v2.1/map-index.json), [approved plates](../maps/generated/v2.1/approved/README.md) and [current checkpoint](checkpoint.json). The [Worldforge guide](../maps/README.md) links the historical painted and draft editions.

Read one exported frame and its canonical owners before describing geography. Render actual coordinates in the frame’s own system, retain placement and completeness labels, and use the live checkpoint to place the current marker. Preserve unplaced locations and unmeasured schematic frames. Record newly played travel, surveys and discovery in their canonical owners before updating future atlas metadata.

Before narrating travel, query the endpoints by ID and verify direction, access, mode eligibility and conditions. `python scripts/calculate_travel.py route --from ID --to ID --mode walking --planning` gives approved alignment distances where available. Omit `--planning` to check the operational graph. Read-only queries leave the expedition clock and player resources unchanged.

## Living Atlas visual presentation

Use the [Living Atlas visual guide](../maps/cartography/README.md) for future map displays. Default to Royal Atlas for the mortal overview and to the frame’s assigned theme for a local or schematic map. Use the [generated file index](../maps/generated/cartography/v1.0/asset-index.json) for the exact SVG and PNG. For an interactive reconstruction, retrieve one frame with `python scripts/export_chat_map.py --cartography --map FRAME` and apply its shared symbols, labels and layer order. Open the Ashvale inset when world-scale names are crowded. Continue using the live checkpoint and keep decoration separate from geography and Theron’s knowledge.
