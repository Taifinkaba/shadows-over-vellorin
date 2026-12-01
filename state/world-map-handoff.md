# World map handoff — Year 860 close

Use the [four-plate atlas](../artwork/maps/year860-expanded-atlas-spec.md) for cartographic presentation, the [label and connection registry](../artwork/maps/year860-expanded-atlas-label-registry.json) for transcription, and the [implementation notes](../artwork/maps/year860-expanded-atlas-notes.md) for the next revision. The [prompt package](../artwork/maps/year860-expanded-atlas-prompt.md) supports both four separate plates and a unified four-panel poster.

Theron’s map marker is at Ashvale Grand Arena within Theron’s Commercial Estate, **Year 860 Day 365, 23:58, ENDED**. The arena star represents the closing snapshot. The maps are conceptual and contain no navigational scale. Read the [campaign checkpoint](checkpoint.json), [continuation handoff](next-chat-handoff.md), and [verification queue](open-verifications.md) before interpreting an unplaced label or resuming action.

Source authority stays with the [geography directory](../entities/mechanics/world-geography.md), [route owners](../entities/mechanics/travel-routes.md), and the relevant location or exploration record. Map visibility grants no in-world discovery, ownership, passage or timing.

## Project Worldforge

Use the [Worldforge guide](../maps/README.md) for the active spatial workflow and the [draft review](../maps/proposals/year860-worldforge-geography-review.md) for the current revision and all available map frames. No initial design group has been approved. The existing canonical owner records govern established lore. The prior illustrated edition remains available.

Before narrating travel, query the origin and destination by entity ID, then check verified direction, access, transport availability and conditions. Use `python scripts/calculate_travel.py location --from ID` and `python scripts/calculate_travel.py route --from ID --to ID --mode walking`. A missing route or scale remains unknown. Use `--draft` only for hypothetical review. The estate, mortal, realm and celestial frames have independent spatial meanings. Record discovery or travel only after it happens in play.
