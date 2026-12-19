# Validation maintenance after Session IV

Elira Dawnpetal’s gameplay report recorded 60 maximum HP and 121 maximum MP. Session IV provisionally implemented 60/119. The player subsequently approved 58/121 to prioritize healing development. The original assessment and intermediate allocation order remain unverified. The existing administrative receipt records the correction once. It adds no XP and leaves her current HP and MP at 37 and 85.

The approved pair is reachable with the existing two-points-per-level growth rules. The receipt keeps all three pairs and leaves allocation order unknown. Elira remains Level 5 with 2,000 XP, STR 12, DEX 10, CON 16, INT 16, WIS 21, CHA 14, equipped DEF 16 and Guild rank D. Her base DEF remains 10. Both current pools are within the revised limits, so no pool adjustment was required.

The live checkpoint is still **Year 862 Day 277, 16:30, Southern trade road, returning caravan, Session IV ENDED**. The checkpoint, finance ledger, public event registry and historical archives are byte-for-byte identical to the PR #100 baseline.

## Running validation

Install both requirements files. Run these commands from the repository root. GitHub Actions runs the historical audit in its own job.

```sh
python -m unittest discover -s tests -v
PYTHONPATH=tests python -m unittest discover -s tests/historical -v
```

## Retirement and consolidation

| Original test module | Disposition and retained evidence |
| --- | --- |
| `test_day137_finance` | Archived the distribution, accounting, integer copper, asset exclusion, custody and historical mana checks. Retired the exact active model and Day 137 live-sheet MP assertions. |
| `test_day156` | Archived closure, stale-fixture rejection, duplicate posting, noncash restitution and finite commitment checks. Retired `test_final_checkpoint` as a live endpoint assertion. |
| `test_day181` | Archived the accepted and rejected finance and resource transitions, replay, read-only views and archived ledger validation. Retired `test_saved_day156_view_is_stale_after_adoption`. Consolidated `test_historical_entity_bodies_preserved` and `test_all_unrelated_authorities_and_old_history_unchanged` under file and revision integrity. |
| `test_day181_final` | Archived repair replay, recovery, maintenance, duplicate payments and projections with the reconciliation fixture. Retired `test_pre_reconciliation_view_is_stale`. Consolidated `test_unrelated_authorities_and_historical_adoption_preserved` under file and revision integrity. |
| `test_day196` | Archived settlement checks, including rejection of duplicate payments, invented accounts and cross-pool vehicle charges. |
| `test_suncrest262` | Archived verification of the aggregate endpoint, unknown commitments, and rejection of reposted differences or included profits. |
| `test_north_return_house` | Retired `test_exact_supplied_snapshot`. Archived negative tests for legacy-format recovery, custody, purchase costs and treasury separation. |
| `test_year853` | Archived Hollow Veil and academy finance mutations. Retired the duplicate whole-repository `test_full_validation`. |
| `test_day145` | Archived unsupported advancement, replay and witness checks. Replaced `test_mira_and_six_dragon_slayer_placements` with an archived placement check. |
| `test_westbridge`, `test_beyond`, `test_worldroot` | Archived their checkpoint, payment, inventory-of-resources and academy finance cases. |
| `test_eternal_legacy` | Moved the Year 860 and Day 60 close tests to `test_eternal_archives`. The dashboard test compares its live projection with canonical state. |

The Confluence simulation tests, Hidden Treasures ownership checks, Mind Behind the Mask boundaries, Thornbridge cases and festival finance checks remain in routine validation. They protect distinct transitions or evidence rules. This change removes no historical source, fixture or compatibility validator. The Day 196 and Suncrest 262 audit cases share one read-only checkout per suite and mutating rows use independent data.

The Session IV finance replay and migration checks use the pinned Session IV close fixture. Live projection tests read the authoritative clock, resource balances, or character sheet. Historical unknowns use review records and administrative receipts. Core validation still checks a live Session IV source against its matching migration and end-of-session rules. A later session can select a new validated source and retain the historical close.

Revision manifests use one chronology. The preservation test walks the complete revision chain, handles file relocations, and checks the original Day 181 unresolved snapshot fingerprint. Phase II tests continue to compare structured historical payloads and reuse centralized whole-file checks. Repeated mutation rows reuse unchanged fixture bytes and roll back edits, deletions, links and newly created files.

## Routine safeguards

| Safeguard | Routine coverage |
| --- | --- |
| Duplicate payments and receipts, unauthorized adjustments and cash/noncash separation | Economy, finance, festival, quest and shared-event tests exercise duplicate or unauthorized postings, noncash awards and independent treasury scopes. |
| Independent mana pools, conservation, recovery and injury | Confluence tests cover conservation and elapsed recovery. Living combat, magic and inventory tests cover pool scope, single payment, consumable ownership, injury and death. |
| Unauthorized XP or advancement | Character progression, Session IV, and shared-event tests require evidence, check per-level budgets, and reject duplicate claims and replay. |
| Inventory, custody and legal status | Living inventory, combat and justice tests verify owner transfers, lawful disposition, and custody implications. |
| Persona knowledge, NPC autonomy and relationships | Character, agency, relationship and context tests verify observer-specific visibility, independent decisions, and consent. |
| Contract verification, payment and closure | Living Guild and quest tests distinguish verification, settlement, release and closure. Session IV tests reject additional historical postings. |
| Historical integrity | Centralized preservation checks cover archived files and their approved successors. The independent audit replays older validators using their own closing evidence. |

Historical tests still depend on several historical formats and legacy validators. Keep these routes while the archived closes depend on them. Append an authorized revision manifest when protected owners change, and register it in the chronology.

## Measured results

| Suite | Tests passed | Wall time |
| --- | ---: | ---: |
| Original routine discovery at PR #100 (`2f13767`) | 542 | 20m 49.52s |
| Revised routine discovery | 485 | 15m 04.67s |
| Separate historical audit | 56 | 2m 48.85s |

Both routine runs used serial unittest discovery with the same Python 3.12 interpreter, dependencies and worker. Wall time includes interpreter startup and discovery. Routine discovery ran 57 fewer methods and took 5m 44.85s less. Counts are unittest methods. Several retired assertions were rows within methods, and one rollback test was added.

Normal and optimized repository validation, the character and relationship validators, the reproducibility check for the relationship migration, and all three Worldforge editions passed. The atlas, people and campaign Chromium smoke checks passed.
