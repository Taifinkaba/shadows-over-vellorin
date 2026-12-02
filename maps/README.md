# Project Worldforge

Worldforge is the spatial layer for Shadows Over Vellorin. It supports a Cartesian atlas, approvals, an illustrated technical map suite, read-only journey calculations, and a local Leaflet viewer.

**Start with the [geographical review](proposals/year860-worldforge-geography-review.md)** for the actual maps, measurements, evidence and approval groups. The initial design is pending player approval. The active game remains ended at Ashvale Grand Arena at Year 860 Day 365, 23:58.

## Authority and data

| Source | Purpose |
|---|---|
| [Existing entity index](../index.json) and entity owners | History, names, ownership, places, governance and played facts. |
| [Spatial catalog](catalog.json) | Frames, features, routes, gateway endpoints, transport profiles, source links and discovery metadata. Placement and route verification are independent. |
| [Initial design](proposals/year860-worldforge-v1.json) | Proposed geometry and scale. Entries become effective in approved view only via a revision-bound approval record. |
| [Historical editions](history/editions.json) | The original illustrated atlas and the initial Worldforge edition. Keep dated assets or immutable commit links when superseding an edition. |
| [Schemas](schemas/) and [legend](legend.json) | Structural contracts and display meaning. |
| [Generated maps](generated/) | Rebuildable presentation. Coordinates are always read from data. |

Coordinates use a top-left origin, positive east X, positive south Y and, for vertical Worldroot, positive up Z. Coordinates are independent of pixels. Leaflet displays physical `[x,y]` as `[height-y,x]`, and the Worldroot cross-section as `[z,x]`. Local frames have their own scale and may have a contextual parent rather than physical containment. Anchor transformations require a reviewed non-null ratio.

`null` geometry is unplaced. `null` scale, time and costs mean unknown. Only calibrated Cartesian frames provide physical distances. The three draft meter frames and Vellorin's kilometer grid are hypothetical. Worldroot, celestial and other schematic frames never inherit the mortal scale. The flat XY plane is used for Shapely polygon integrity checks, with separate validation of all stored coordinate dimensions.

## Run locally

From a repository checkout:

```sh
python -m pip install -r requirements-dev.txt -r requirements-worldforge.txt
python scripts/validate.py
python scripts/validate_maps.py
python scripts/render_maps.py --png
cd tools/atlas-viewer
npm ci
npm run dev
```

Open **http://127.0.0.1:4173** on the machine running the viewer. Toggle **Preview proposed geography** to inspect the draft. Use Edition to compare with the archived painted sheets, Map and breadcrumbs for nested navigation, and the route planner to measure or plan. The server binds to loopback and serves a fixed asset allowlist. It is a local development server. No hosting or GitHub Pages deployment is configured. Any future public build requires separate authorization and a review of generated data and public asset allowlists.

Run browser smoke tests with `npm test` in the viewer directory using Chromium at `/usr/bin/chromium`, or set `CHROMIUM_PATH`. Python tests run with `python -m unittest discover -s tests -p test_worldforge.py` from the root.

## Travel and AI retrieval

```sh
python scripts/calculate_travel.py location --from 'Ashvale Grand Arena' --draft
python scripts/calculate_travel.py maps
python scripts/calculate_travel.py checkpoint
python scripts/calculate_travel.py distance --from eastrun --to caelthorne --draft
python scripts/calculate_travel.py route --from ashvale-estate --to eastrun --mode walking --draft
python scripts/calculate_travel.py route --from aetherion --to elaris --format json
python scripts/export_player_atlas.py /tmp/vellorin-player.json
```

The location query returns one feature, frame metadata, connected routes, source references and up to eight nearby placed features on its calibrated frame. Null measurements preserve the reason a result cannot be calculated. Route plans expose evidence, direction, eligibility, conditions and unknowns. `--draft` explicitly enables hypothetical geometry and proposed example speeds. The default excludes unverified physical roads. Gateway requirements still apply to a verified transition.

Distance is the sum of Euclidean segments within a frame. Movement estimates multiply base time by terrain, weather and load factors, each applied once. The Python API accepts `hoursPerDay`, `preparationSeconds`, and `cooldownSeconds`; non-travel hours between completed movement days are added separately. Missing speed, distance or costs remain null. Shortest, fastest, least mana and cheapest use distinct weights. If an entirely known weighted path is unavailable, the engine can return an explicitly incomplete path. A draft example does not establish mount, vehicle or mana availability.

## Contributor workflow

1. **Discoveries:** Record the played fact in its entity owner first. Add the ID and source to the spatial catalog with discovery, visibility, effective era and placement. Leave position null if unsurveyed. Keep proposed designs and character knowledge independent.
2. **Terrain and political boundaries:** Add connected lines or closed polygons in a new draft frame or review group. Reference the entity owner, document parent territory and exceptions, and explain overlapping subdivisions or disputed borders on both records.
3. **Roads and gateways:** Keep ordinary routes inside one frame with geometry exactly anchored at the destination points. Add historic measurements as evidence. A verified current route needs separate authorization and access knowledge. Gateways use independent endpoint IDs, direction, verification, requirements and nullable resource values. Lock inaccessible transitions.
4. **Local maps:** Register a stable frame, axis directions, bounds, evidence, scale status, parent relationship and known entry/exit features. Store a parent anchor only when it is sourced or introduced in an explicit design proposal. Keep property and institutional owners distinct.
5. **Approvals:** Preview and inspect the [review](proposals/year860-worldforge-geography-review.md). Export a request from the viewer, or run `python scripts/approve_geography.py request new-request.json --group landmass --revision SHA256`. A request or a merged PR changes no approval state. Following an explicit player decision for an exact revision, apply with `python scripts/approve_geography.py apply maps/approvals/DECISION.json --group landmass --revision SHA256 --approval-ref 'Player decision reference'`. Run the map validator and regenerate map assets. Keep the approved proposal bytes pinned. For a subsequent published edition, archive the catalog and proposal by revision or reference their immutable commit, then carry approved geometry into the next catalog with the same IDs and documented provenance. Record actual survey refinements or approved relocations with dates and reasons.
6. **State and privacy:** A presented map, selected route or exported request never advances time, spends resources or adds player knowledge. Keep confidential data in a private overlay outside the public checkout. The Python API supports an explicit GM overlay for private processing. The local viewer uses only the player-filtered export and offers no private overlay endpoint. Review search results, references and route endpoints for leaks before any future publication.

## Current review edition

[Worldforge v2](proposals/year860-worldforge-v2-geography-review.md) is the active draft. The [historical register](proposals/year860-worldforge-v2-reconciliation.json) covers all sixteen corrections, source paths, prior vs revised travel lengths, and every prior unplaced feature. V1's proposal, generated art and review remain available.

- The viewer defaults to a player-safe V2 data view. Enable **Preview proposed geography** for geometries. Switch to the V1 comparison edition or the original illustrated atlas through the edition picker.
- Regenerate V2 with `python scripts/render_maps.py --png`. The output lives in `maps/generated/v2`. Pass `--edition year860-worldforge-v1` only when deliberately checking the original output.
- Print one chat frame with `python scripts/export_chat_map.py --map eternal-barrier --edition year860-worldforge-v2 --draft`. Omit `--draft` for the approved view. Use `python scripts/export_chat_map.py --generate --draft` for the checked-in focused exports. Early v2 geometries are already compact and the exporter retains exact shared vertices. Where a survey adds higher-resolution geometry, generalize only a derivative that preserves topology, endpoints and scale.
- Reproduce the reviewed proposal with `python scripts/reconcile_worldforge.py /tmp/worldforge-v2-rebuilt.json`. The builder requires a new filename. Compare the output to the checked-in proposal before replacing any revision. Refresh the reconciliation index with `python scripts/build_worldforge_evidence.py` and rerender affected assets after review.
- Decisions are bound to the exact V2 SHA-256. Use `--edition year860-worldforge-v2` with the approval CLI. The `reject` and `request-changes` actions export feedback outside the applied approvals directory. Supply `--reason`. Dependencies are checked before application. V1 approvals, if any, apply only to V1.

## Active review edition — Worldforge V2.1

[V2.1 final approval review](proposals/year860-worldforge-v2.1-final-approval-review.md) is the current edition. V1, V2 and the original painted atlas remain accessible. No group has permanent approval from this review.

- The local viewer runs with `cd tools/atlas-viewer && npm ci && npm run dev`. It exposes draft, effective and historical V1/V2 views and exports review requests or feedback.
- `python scripts/export_chat_map.py --map vellorin-physical --draft` gives a focused draft view. Omit `--draft` for effective approved or historical geometry. Use `--edition year860-worldforge-v2` for the older edition.
- `python scripts/calculate_travel.py route --from eastrun --to briarfall-crossing --draft` gives a geometry-only hypothetical comparison. `--planning` admits already approved alignments for planning without treating access as verified. The default keeps operational requirements.
- `python scripts/render_maps.py --png`, `python scripts/export_chat_map.py --generate --draft` and `python scripts/export_chat_map.py --generate` rebuild the separate V2.1 derivatives. Edit source data through an explicit reviewed edition and regenerate evidence with `python scripts/build_worldforge_v21_reports.py`.
