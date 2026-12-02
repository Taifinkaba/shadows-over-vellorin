# Worldforge V2.1 permanent approval

The player expressly authorized all ten geographical design groups in sections 1 and 38 of *Worldforge V2.1 Permanent Geographical Approval and Canonical Atlas Activation*. The repository approval engine applied proposal `year860-worldforge-v2.1` at SHA-256 `f15cce35d58ef0420934a45cb90047b58c1682f7077dfe561fe5e88ffd2dc50e`. One [applied record](../approvals/year860-worldforge-v2.1-player-approved.json) records the decision and checkpoint. See the [final review](../proposals/year860-worldforge-v2.1-final-approval-review.md) for scope and the [historical request](../proposals/year860-worldforge-v2.1-approval-request.json) for its group-by-group limits.

The approved groups are landmass, borders, settlements, terrain, transport, regional, holdings, worldroot, realms and celestial. The proposal hash and all five pinned inputs were verified. Borders, settlements and terrain each depend on landmass. Transport depends on landmass and settlements. The effective Tiravel transform loaded only after both the regional and landmass requirements were satisfied. DSI Academy remains contained in Greyhaven Valley with an unmeasured parent attachment.

## Active atlas

| Measure | Effective result |
|---|---:|
| Spatial features | 403 |
| Placed features with approved design | 342 |
| Unplaced features | 61 |
| Map frames | 51 |
| Detailed / partial / schematic / unplaced frames | 3 / 27 / 18 / 3 |
| Road records / historically verified gateway records | 23 / 2 |
| Calibrated frames | 8 |

Vellorin and Tiravel use 1,000 meters per coordinate unit. Greyhaven Valley, DSI Academy, Ashvale Lodge, Theron's Commercial Estate, Crownway and Westwind use 1 meter per unit. Other frames retain their original scale status. The road inventory retains six historical and 17 proposed operational records.

The effective feature and road geometry matches the reviewed geometry. Coordinate changes, physical scale changes, ownership changes, added features and removed features each total zero. The owned acreage remains 280 at the Commercial Estate, 60 at Crownway and 120 at Westwind, for 460 acres. Proposed expansion remains unpurchased. Evergreen Trail remains approximately 2.4 km. Ashvale Grand Arena retains eight obelisks and 44 categorized modules. Eternal Barrier retains 42 categorized nodes.

## Maps and retrieval

- [Approved SVG and PNG index](../generated/v2.1/approved/README.md) links 68 SVG maps and their 68 PNG previews. The older V2.1 directory retains its 72 reviewed SVGs and 15 PNG previews.
- [Effective chat index](../exports/chat/year860-worldforge-v2.1/map-index.json) and [historical draft chat index](../exports/chat/year860-worldforge-v2.1/map-index-draft.json) each cover 56 views. Effective geometry is available without the draft flag.
- [Local Leaflet instructions](../README.md#run-locally) cover the viewer. Its effective V2.1 API is player-filtered. Design review shows the ten group decisions and exact revision. Older editions and the painted atlas remain selectable. The viewer runs on loopback.

## Read-only travel checks

Run `python scripts/calculate_travel.py route --from ID --to ID --mode walking --planning`. Running the same command without `--planning` checks the operational graph.

| Origin | Destination | Approved route distance | Operational query |
|---|---|---:|---|
| Ashvale Estate | Eastrun | 7.40 km | Unavailable |
| Eastrun | Briarfall Crossing | 12.72 km | Unavailable |
| Caelthorne | Eastrun, via Ashvale Estate | 98.50 km | Unavailable |
| Caelthorne | Ironhollow Hold | 201.89 km | Unavailable |
| Caelthorne | Rivermere | 199.36 km | Unavailable |
| Caelthorne | Briarfall Crossing | 105.41 km | Unavailable |
| Aetherion | Elaris | Unknown | Incomplete. Requires an authenticated living gateway. |
| Hollow Veil boundary | Worldroot | Unknown | Incomplete. Requires established infrastructure. |

The six road results leave journey duration and current access unresolved. The Hollow Veil site itself has no eligible route to Worldroot in either mode. The boundary endpoint reports the documented conditional transition. Both gateway results preserve unknown time, distance and mana. Operational direction and access qualifiers remain intact.

## Remaining geographical uncertainty

The 61 unplaced features remain unplaced. Ashvale Estate, Briarstone Cottage and Aetherion Grand Transit City lack internal placements. The transit city still has seven gateway records with unknown destinations. The other partial and schematic frames retain their completeness and measurement limits. Worldroot heights and astronomical distances are unresolved. Aethoria, unnamed seas and the world beyond the mapped region remain unsurveyed or unresolved where recorded. The effective discovery totals remain 243 unverified, 132 historically known, 26 discovered and two partially explored. The geography approval preserves the historical evidence and what Theron has visited, surveyed or discovered.

## Validation

| Command or check | Exit status | Result |
|---|---:|---|
| `python scripts/approve_geography.py apply …` | 0 | Single exact-revision record written |
| Duplicate `approve_geography.py apply` attempt | 2, expected | Existing group rejected and applied record count stayed at one |
| `python scripts/validate.py` and `python -O scripts/validate.py` | 0 each | 518 entity records, 41 archive modules and valid checkpoint |
| `python scripts/validate_maps.py` | 0 | V1, V2 and V2.1 passed |
| `python scripts/render_maps.py --png` | 0 | 68 SVGs and 68 readable 1050-pixel-wide PNGs |
| `python scripts/export_chat_map.py --generate` | 0 | 56 exports matched live player-filtered data |
| `python -m unittest discover -s tests -p 'test_worldforge*.py'` | 0 | 19 targeted tests passed |
| `npm ci --cache /tmp/worldforge-npm-cache` and `npm test` | 0 each | Chromium viewer smoke checks passed |
| Full Python suite in two parallel batches | 0 each | 252 passed (131 and 121), zero failures |
| `git diff --check` and protected-source comparison | 0 each | Clean diff and unchanged protected source bytes |

The first npm install could not write its default cache. The writable cache retry succeeded. CairoSVG rendered successfully with Fontconfig cache warnings. Initial targeted testing identified a route fixture that assumed every road had a placement field. The regression assertion now permits records with no placement status. The campaign validator retains its preexisting notice about 18 pending quest answers and 14 unfilled clue routes.

The checkpoint remains **Year 860 Day 365 at 23:58, ENDED**, at Ashvale Grand Arena. The checkpoint, both finance ledgers, entity records and archive were compared with the base branch and remain byte-identical. Campaign time, the 558,688 GP domestic treasury, character statistics, inventory, equipment and magical mastery remain unchanged.
