# World map handoff — Year 860 close

Use the [four-plate atlas](../artwork/maps/year860-expanded-atlas-spec.md) for cartographic presentation, the [label and connection registry](../artwork/maps/year860-expanded-atlas-label-registry.json) for transcription, and the [implementation notes](../artwork/maps/year860-expanded-atlas-notes.md) for the next revision. The [prompt package](../artwork/maps/year860-expanded-atlas-prompt.md) supports both four separate plates and a unified four-panel poster.

Theron’s map marker is at Ashvale Grand Arena within Theron’s Commercial Estate, **Year 860 Day 365, 23:58, ENDED**. The arena star represents the closing snapshot. The maps are conceptual and contain no navigational scale. Read the [campaign checkpoint](checkpoint.json), [continuation handoff](next-chat-handoff.md), and [verification queue](open-verifications.md) before interpreting an unplaced label or resuming action.

Source authority stays with the [geography directory](../entities/mechanics/world-geography.md), [route owners](../entities/mechanics/travel-routes.md), and the relevant location or exploration record. Map visibility grants no in-world discovery, ownership, passage or timing.

## Project Worldforge

Use the [Worldforge guide](../maps/README.md) for the active spatial workflow and the [draft review](../maps/proposals/year860-worldforge-geography-review.md) for the current revision and all available map frames. No initial design group has been approved. The existing canonical owner records govern established lore. The prior illustrated edition remains available.

Before narrating travel, query the origin and destination by entity ID, then check verified direction, access, transport availability and conditions. Use `python scripts/calculate_travel.py location --from ID` and `python scripts/calculate_travel.py route --from ID --to ID --mode walking`. A missing route or scale remains unknown. Use `--draft` only for hypothetical review. The estate, mortal, realm and celestial frames have independent spatial meanings. Record discovery or travel only after it happens in play.

## Current draft edition — Worldforge v2

The campaign remains **ENDED at Ashvale Grand Arena**, Year 860 Day 365, 23:58. The [v2 review](../maps/proposals/year860-worldforge-v2-geography-review.md) links the revised maps, evidence and all ten approval groups. The [v1 review](../maps/proposals/year860-worldforge-geography-review.md) and the painted atlas remain available as earlier editions. V2 geographical placement is pending player approval.

For chat maps, first read [the latest checkpoint](checkpoint.json) and select a frame from the [chat index](../maps/exports/chat/year860-worldforge-v2/map-index-draft.json). Read only the relevant export and owning source records. Render its actual geometry in its own coordinate frame, display its proposal or approval status, include a scale only where supplied, and highlight the current marker when the feature belongs to that frame. Refresh the marker from the live checkpoint for later sessions. Never infer spatial facts from the painted atlas or mix mortal coordinates with schematic realm positions.

From a checkout, use `python scripts/export_chat_map.py --map vellorin --edition year860-worldforge-v2 --draft` for review, or omit `--draft` for approved information. The route CLI defaults to the v2 edition. Use proposed travel only with a visible qualification. An approved map does not itself verify current access, transportation availability, an expedition, or discovery. A chat session requires only the structured export and its sources. The Leaflet viewer is optional.

## Active edition — Worldforge V2.1

Read the latest campaign checkpoint and the [final geography review](../maps/proposals/year860-worldforge-v2.1-final-approval-review.md). V2.1 preserves all V2 geometry and separates historical knowledge, visits, exploration, design approval, completeness, scale and attachment. The current session remains ended. [Pending request](../maps/proposals/year860-worldforge-v2.1-approval-request.json).

For play, use the [effective chat index](../maps/exports/chat/year860-worldforge-v2.1/map-index.json) and the current checkpoint as the scene marker source. Use the [draft chat index](../maps/exports/chat/year860-worldforge-v2.1/map-index-draft.json) for explicitly hypothetical review. Read a single exported frame and its owners before describing geography. Do not advance the expedition clock on a planning query. Route geometry does not verify access. Record newly played travel, surveys and discovery in their canonical owners before updating future atlas metadata.
