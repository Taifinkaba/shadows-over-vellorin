# Worldforge V2.1 final geographical approval review

## A. Decision summary

**Review only.** The pending [V2.1 proposal](year860-worldforge-v2.1.json) has SHA-256 **f15cce35d58ef0420934a45cb90047b58c1682f7077dfe561fe5e88ffd2dc50e**. Its exact bytes bind the catalog, V2 proposal, approval schema and decision code by hash. Neither preparation nor merge applies approval.

V2.1 carries forward **403 spatial features, 51 map frames, 23 road records and two verified gateways**. It reconciles metadata without adding any surveyed geography or changing the ended campaign. Zero V2 geometries or numerical scales were changed. The coverage review retains three unplaced frames, and 243 individual feature discovery statuses remain unverified. Unresolved placement and operational limits stay in the underlying records. [Geometry audit](../reports/year860-worldforge-v2.1-geometry-diff.json) · [Validation report](../reports/year860-worldforge-v2.1-validation-report.md).

## B. Geographical preservation

The draft retains the 1,200 × 850 km known region at 1 km/unit, the expanded ocean viewport, independent Tiravel island and five-realm framework. The Commercial Estate still models 280 owned acres separately from unpurchased expansion. Evergreen Trail remains approximately 2.4 km. The Retreat remains within the estate. Arena engineering retains two test and six combat obelisks and 24/12/8 modules. Worldroot stays independent and schematic. The Frontier evidence, seven unassigned gateway slots and both verified passages retain their existing qualifiers. The Eternal Barrier engineering frame still has six primary, twelve secondary and twenty-four outer nodes.

[Mortal map](../generated/v2.1/worldforge-sheet-1.svg) · [Holdings](../generated/v2.1/worldforge-sheet-2.svg) · [Realm network](../generated/v2.1/worldforge-sheet-3.svg) · [Celestial atlas](../generated/v2.1/worldforge-sheet-4.svg) · [Original V2 review](year860-worldforge-v2-geography-review.md).

## C. Discovery reconciliation

| Discovery | V2 | V2.1 |
|---|---:|---:|
| Unverified | 402 | 243 |
| Discovered | 1 | 26 |
| Historically known | 0 | 132 |
| Partially explored | 0 | 2 |

Tiravel and First Citadel have historical visits. Verdant Refuge is remotely known with peaceful contact. Ivory Expanse and the Mirror Repository retain partial exploration. Sevenfold Haven remains known, with full access unresolved. The four prospective settlements remain historical designs. Engineering records retain their established groups and proposed coordinates, with visiting or exploration marked inapplicable where appropriate. The register distinguishes an evidence-supported historical event from new campaign progression or a proposed coordinate. [Discovery evidence by feature](year860-worldforge-v2.1-discovery-reconciliation.json).

## D. Travel planning

| Leg | Preserved V2.1 draft geometry | Historical comparison |
|---|---:|---|
| Ashvale Estate → Eastrun | 7.40 km | Slightly over two hours, mode unknown. Example walk takes 1 h 51 min. |
| Eastrun → Briarfall | 12.72 km | About three walking hours. Example walk takes 3 h 11 min. |
| North Waystation → Brackenford | 2.98 km | About 35 wagon minutes. Example run takes about 40 min. |
| Brackenford → Cottage | 0.60 km | About eight walking minutes. Example walk takes about nine. |
| Caelthorne → Briarfall | 105.41 km | Earlier prospective 1–2 wagon days, about 2.93 movement days using the example profile. |

The detailed comparison preserves all 23 records, including route direction, source interval and plan-only estimates calculated at 4 km/h walking and 4.5 km/h wagon, with eight wagon movement hours per day. The Westbridge expedition’s seven days include contracts, supplies and rest. Operational routing still requires verified access. The separate planning mode can use future approved geometry with unverified access while leaving unknown speed, time and resource values null. [Full travel comparison](../reports/year860-worldforge-v2.1-travel.json).

## E. Local map completeness

There are **3 detailed, 27 partial, 18 schematic and 3 unplaced** draft frames. The Ashvale family estate and Briarstone Cottage retain known identity and ownership context without surveyed footprints. Grand Transit City lists the seven identified gateway slots without placing them. DSI is a partial local plan within Greyhaven Valley. Completeness is based on reviewed scope, separate from approval, scale, ownership, and player knowledge. [All 51 coverage records](../reports/year860-worldforge-v2.1-map-coverage.json).

## F. Validation and outputs

Assets preserve V1 and V2 and use the separate [V2.1 generated directory](../generated/v2.1/). [Draft chat index](../exports/chat/year860-worldforge-v2.1/map-index-draft.json) and [effective chat index](../exports/chat/year860-worldforge-v2.1/map-index.json) are separate. In the effective edition, unapproved coordinates remain unavailable. [Validation results](../reports/year860-worldforge-v2.1-validation-report.md).

## G. Dependencies and final recommendations

| Group | Recommendation | Scope and conditions |
|---|---|---|
| Landmass | Ready | Mainland, Tiravel and the regional scale. Planetary extent stays open. |
| Borders | Ready with Landmass | Political and administrative geometry. No additional sovereignty. |
| Settlements | Ready with Landmass for placement | Existing design and evidence grades. No new visits or surveys. |
| Terrain | Ready with Landmass | Draft terrain and watersheds. No navigational certification. |
| Transport | Ready with Landmass and Settlements for alignments | Geometry only. Unverified access and historical discrepancies remain visible. |
| Regional | Ready for local designs | Partial and contextual layouts only. Tiravel’s calibrated parent attachment takes effect only with both Regional and Landmass. |
| Holdings | Ready | Independent internal plans and existing acreage. No acquisition, new building or calibrated world attachment. |
| Worldroot | Ready as schematic | Local organization and Upper Currents; no physical world scale. |
| Realms | Ready as schematic | Existing networks and qualified historical relations; incomplete gateway data remains unresolved. |
| Celestial | Ready as schematic | Proposed engineering arrangement; no astronomical distances or new certification. |

Regional scope cannot promote unapproved parent geometry. DSI containment is established but remains uncalibrated. Contextual settlement plans, internal estate plans, Worldroot and celestial engineering do not inherit the mortal frame’s approval or scale.

## H. Explicit approval checklist

- [ ] Landmass
- [ ] Borders
- [ ] Settlements
- [ ] Terrain
- [ ] Transport
- [ ] Regional
- [ ] Holdings
- [ ] Worldroot
- [ ] Realms
- [ ] Celestial

The [prepared request](year860-worldforge-v2.1-approval-request.json) has status **requested**, no approval reference, and permanent approval set to false. After explicit player confirmation, substitute only the approved groups and the player’s decision reference:

```bash
# Future operation only, after the player explicitly authorizes the listed scopes.
python scripts/approve_geography.py apply maps/approvals/year860-v2.1-PLAYER-DECISION.json \
  --edition year860-worldforge-v2.1 \
  --revision f15cce35d58ef0420934a45cb90047b58c1682f7077dfe561fe5e88ffd2dc50e \
  --group APPROVED_GROUP --approval-ref 'EXPLICIT_PLAYER_DECISION_REFERENCE'
```

If approved, regenerate maps and exports after recording the decision. Requests, rejection and deferral remain outside the applied approvals directory. Campaign time remains **Year 860, Day 365, 23:58, ENDED at Ashvale Grand Arena**.
