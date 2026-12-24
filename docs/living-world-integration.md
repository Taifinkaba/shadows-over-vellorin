# Final Living World integration

The final integration joins the approved systems in PRs #101–108 on one campaign clock. The integration baseline was **Year 862, Day 277, Harvestfall 4, 4:30 PM, southern trade road, returning caravan, Session IV ended**. The [checkpoint](../state/checkpoint.json) determines the current endpoint.

## Authority and dependencies

| Authority | Consumers and boundary |
| --- | --- |
| [Checkpoint and campaign calendar](campaign-calendar.md), [geography](geography-and-travel.md) | One epoch for dates, weekdays, elapsed intervals, recurrence, scope, and original labels. Scene location does not imply coordinates or regional weather. |
| [Climate](regional-climate.md), [celestial cycles](celestial-cycles.md), [persistent weather](persistent-weather.md) | Regional normals and astronomical cycles feed weather projections. Weather records, authorized simulation, forecasts, and expectations remain distinct. Geography and local weather can remain unknown. |
| [Inventory](inventory-system.md), [clothing and exposure](clothing-and-exposure.md) | Owned equipment, fit, weather preparation and exposure. No inherent outfit grant, equipment change, transaction, or injury. Existing health rules own actual effects. |
| [Cultural and personal calendars](cultural-calendars.md), [seasonal life](seasonal-life.md) | Scoped appointments, community schedules, agriculture, botanical and wildlife opportunities, commerce and ordinary activities. Available opportunities, real stock, observed outcomes and permission have different evidence. |
| [Economy](economy-system.md), businesses and [factions](faction-system.md) | Actual financial and commercial effects route through source receipts. The festival owns planned milestones and independent supplier decisions. |
| [Agency](npc-agency.md), relationships and [travel](travel-system.md) | People choose their own schedules, participation and refusals. Garrun commands Crossroads. New Shadow Legion involvement needs approval or an existing valid operation. |
| [Combat](combat-system.md), character progression and [shared events](shared-event-ledger.md) | Verified rolls, applied outcomes, XP and owner writes keep their existing evidence and duplicate controls. Time alone or ordinary activity creates no progression. |

## The dashboard and GPT context

The local [campaign journal](living-world-release.md) keeps a compact header with the current persona, public rank, calendar, location, equipped DEF, HP and personal MP. The environment line distinguishes a reference season from actual conditions. Relevant equipment evidence and severe warnings use existing sources. Eighteen GM sections open independently and fetch only their own records. Expanding, drafting, or copying an action never performs it. The public journal serves the reviewed directory and excludes the private scene, balances, hidden identities, private appointments and faction sections. Keep the local GM link and its generated handoffs private. The local GM server can take a verified region and explicitly named private weather and clothing saves. It does not accept save filenames or scope changes from a browser request.

| Tier | Retrieval |
| --- | --- |
| 1 | `python scripts/campaign_context.py --play-context player` for the active persona’s essential scene. Use `--gm --play-context gm` for trusted GM use. |
| 2 | Add `--section environment` or another stable panel ID for a focused view. Existing actor/topic and `--level 2` tools retain their sourced abilities, combat, travel, inventory, agency and participant inputs. Supply only actual participants and authorized private saves on trusted paths. |
| 3 | Use existing Levels 3–5 and `index.json` for a named system, exact entity, or filtered reference records. Retrieve detailed sheets, ledgers or historical records when needed. |

Each essential view carries the checkpoint and projection identities. During play a trusted caller can supply a reviewed in-memory scene snapshot so resource and scene changes are visible before the campaign owners are reconciled. Use `context_changes` to report only changed fields within the same persona and access scope. A newer checkpoint requires a refresh unless the trusted caller can identify the verified predecessor. Domain requests can reject stale checkpoint IDs. Keep source references and unknown values in the generated views. For future observed weather, supply the established region and the authorized observation view. GM-only modeled conditions stay behind the trusted scene boundary.

In GPT use supported independent disclosures or compact labeled summaries with details on request. Assign letters to relevant actions, including a custom action. When controls are available they may prefill a proposal. In text, display the letter and action as ordinary text. Keep meaningful choices with the player and show actual rules, modifiers, dice and consequences when uncertainty needs a roll. A supplied test roller is labeled as such. Use named speakers and attribute each spoken line. Use the [permanent narration rules](narration-format.md) for speaker attribution, bounded narration and mechanical resolution. Chromium verifies repository controls, independent disclosure, keyboard access and responsive layout. GPT rendering depends on the active client.

The trusted campaign workspace lazily loads an optional Culinary disclosure
with twelve independent sections and exact recipe lookup. The existing draft
text field accepts culinary proposals. The public journal and compact default
projection retain their prior scope. [Culinary guide](culinary-system.md)

## Authorized scene intervals

`living_world_play.resolve_interval` accepts the existing downtime slots, actual start and end, authorizations, current weather state, and individually verified exposure inputs. It uses the canonical clock for concurrent travel, research or independent work. It stages the same elapsed time once, segments at clock and weather boundaries, and delegates progression to the existing weather and clothing models. It cannot initialize weather. Initialize a verified region with the weather owner only after explicit gameplay authorization. Maintain route conditions and wearer reviews as separate inputs, and apply a consequence once through the relevant owner.

Use the existing agency schedule, persona and capability checks for concurrent personal work and independent NPC activities. An appointment or opportunity is a plan until the acting person agrees and a played outcome is evidenced. Use `living_world_play.market_context` to keep reference prices, seasonal estimates and independently resolved merchant quotations distinct. Trade, hiring, inventory and progression still use their actual owners and receipts.

Use `resolve_check` for a sourced d20 check when the existing action requires one. It verifies authority and modifiers before rolling. Record the check ID and actual result in the existing event workflow. Reject an already recorded ID on replay. Apply actual consequences and update the authoritative owners through approved play before narrating outcomes.

## Session boundaries and private state

Inspect accepted main and the authoritative checkpoint. In the local CLI, `--accepted-revision` can verify a full observed main commit before printing a projection. START SESSION reads the scene, persona, appropriate companions and assignments, quests, calendar, weather, clothing, seasonal commitments, and uncertainty using existing startup readers. Verify private save paths and timestamps, inspect mismatches, and preserve established state. The read-only tools can be used for review while the campaign is still ended.

END SESSION stops the clock at the final played instant. Record only actual outcomes, keep pending commitments and unresolved questions, and assemble the reviewed ordered events and owner receipts. `living_world_play.review_close` validates the close packet, reviews actual activities, prepares private weather and clothing bytes when present, and creates distinct Codex and GPT handoffs. Use its optional isolated candidate review with the existing `session_bridge.reviewed_batch` for the same all-or-nothing owner verification. The authority owner still writes actual accepted changes to a branch. Use the [session procedure](living-world-sessions.md), [event reconciliation](shared-event-ledger.md), and [validation guide](validation.md) for the checkpoint, chronicle, changelog and event ordering. Keep private saves and supplier, relationship or faction details out of the public tree.

Generate the current compact copy-paste Session V sheet locally with `python scripts/campaign_context.py --continuation`. It is a private projection derived from the current checkpoint, not a historical transcript or a gameplay command.

## Readiness review

| Status | Finding |
| --- | --- |
| Implemented and validated | Calendar, recurrence, scoped projections, contextual dashboard, simultaneous interval integration, existing owner routing, compact handoffs, and both prior seasonal-life and clothing startup integrations. |
| Implemented with limitations | Weather, climate, exposure, markets, and ecology depend on sourced geography, physiology, actual holdings, valid simulation inputs, and observed conditions. The present road has no established local weather or quantitative protection. |
| Framework available | Private weather and exposure saves, planned activities, and estimates are supported. The committed road checkpoint and public state register establish no active regional weather or outfit simulation. |
| Unresolved | Local region and sky coordinates, supplier replies, actual delivery, unresolved Session IV evidence, and independent research certification stay with their original owners. They do not prevent resuming the recorded scene. |
| Future optional enhancements | Additional reviewed regional data, owner-specific dashboards, and richer private presentation may extend the same interfaces. |

The existing endpoint is ready for an authorized resume using the verified systems. The final release stays in review until player approval, merge and independent passing post-merge validation. No automatic startup or advancement is part of this integration.

## Performance measurements

Run `python scripts/benchmark_living_world.py --repetitions 9` from the repository. JSON sizes are compact UTF-8 bytes. The baseline is the merged PR #108 checkout, with its original GM startup projection used by the dashboard. The same checkout, indexed source set and exact-query shape were used for comparison. Timings came from a shared executor under differing load, so byte counts are the more reliable comparison. The full startup intentionally includes an extra environmental projection for review.

| Measurement | Baseline | Final |
| --- | --- | --- |
| Essential GM scene | 7,110 B and 113.87 ms median | 2,506 B and 0.58 ms median |
| Detailed scene startup with one participant | 15,278 B and 317.48 ms median | 16,130 B and 626.25 ms median |
| Warm exact lookup against 2,149 GM index rows | 1,475 B and 5.68 ms median | 1,475 B and 10.03 ms median |
| Environment panel alone | — | 1,095 B and 103.37 ms median |
| One synthetic region advancing 24 hours with incomplete normals | — | 5.29 ms median |
| Repository validation | — | 3.988 s wall time |
| Loopback Chromium, document navigation to populated private header and panels, 1280 × 800 | — | 1,988 ms cold and 164 ms median across seven warm navigations |

The compact scene is **65% smaller in bytes**. Legacy detailed startup and indexed lookup remain available. The measurements used an in-memory weather fixture and no campaign state writes.
