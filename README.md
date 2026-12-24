# Shadows Over Vellorin — Entity-Based Canon Repository (v2)

**Source of truth:** `entities/` contains small, authoritative entity records. `state/checkpoint.json` is the current snapshot, **not** a replacement for historical events. `index.json` provides ID/type/path lookup.

## Retrieval (normal ChatGPT)
1. Fetch `README.md`, `governance/precedence.md`, and `state/checkpoint.json`.
2. Search `index.json` for the **specific character, location, quest, item or mechanic**. Fetch only relevant `entities/<type>/<id>.md` files (usually 1–4).
   For verified Theron mechanics, fetch `entities/mechanics/theron-abilities.md`, `entities/mechanics/theron-skills.md`, or `entities/mechanics/theron-spells.md`. Financial ownership and custody boundaries are in `entities/mechanics/party-finances.md`. None requires full-repository ingestion.
3. For disputes, follow the entity's `source_refs` into the historical modules or `archive/session-handoffs/`; the original three intact documents remain under `archive/`.
4. This repository is **public** by player direction. Keep unrevealed GM material in separate private storage, and use claim-level discovery evidence before narrating information as Theron's knowledge.
5. Avoid full-repository ingestion. For scene recaps, use current checkpoint plus relevant entities.

## Codex change flow
Work in a `lore/*`, `session/*` or `reconcile/*` branch, or an explicitly user-requested maintenance branch. Change targeted entity files and, if in-game progress occurred, update `state/checkpoint.json` in the **same PR**. Update `changes/CHANGELOG.md`. Install `requirements-dev.txt`, run `python scripts/validate.py` and `python -m unittest discover -s tests -v`; wait for user approval to merge. No direct pushes to protected `main`.

The [validation retirement report](docs/validation-modernization.md) lists the routine and historical audit commands and the coverage retained in each.

## Data model
Each entity Markdown file has YAML frontmatter: `id`, `type`, `status`, `visibility`, `source_refs`. `index.json` is the machine-readable routing directory. `archive/legacy-modules` preserves original split files **as evidence, not current instructions**. Earlier source material was not rewritten or discarded. Optional `checkpoint_values` expose established snapshot facts for comparison with the checkpoint; they do not advance the campaign. See `docs/validation.md` for the schema, test commands and limits, and `archive/README.md` for source-path resolution.

## Calendar

The [Living Calendar guide](docs/campaign-calendar.md) explains how to derive month, weekday and recurring date rules from the authoritative campaign clock.

The [celestial cycles guide](docs/celestial-cycles.md) covers solar, lunar and astronomical projections from the same clock.

The [cultural calendar](docs/cultural-calendars.md) lists recurring holidays and gives scheduling and participation rules for local celebrations and personal commitments.

[Seasonal life](docs/seasonal-life.md) routes agriculture, ecology, commerce, NPC schedules and ordinary activities through the existing campaign authorities.

[Final Living World integration](docs/living-world-integration.md) links the compact campaign interface, gameplay authorization, and Session V continuation.

## Cooking and recipes

The [Living Culinary System](docs/culinary-system.md) defines recipe references,
training, ingredient and equipment references, read-only preparation and preservation
checks, and individual meal experiences. Use the original inventory, economy, agency,
calendar, relationship and character owners for played outcomes. The trusted campaign
workspace can open culinary panels and draft proposals on demand.

## Geography and travel

[Travel retrieval guide](docs/geography-and-travel.md) routes to the indexed location hierarchy, road registry and travel procedure. Historical reports, proposed corridors and unknown conditions remain distinct; no automatic travel or resource spending.

[Persistent weather](docs/persistent-weather.md) documents authorized simulation, local observations, forecasts and travel inputs.

[Clothing and exposure](docs/clothing-and-exposure.md) documents fit, outfits, protection and exposure on the campaign clock.

## Settlements and services

[Settlement directory](docs/settlement-directory.md) routes historical locality/property records and the [ten approved Phase 2 settlement designs](docs/phase2-settlements-and-services.md), with parent-scoped business/service records. Unknown owners, prices and stock stay unknown; no automatic income, purchases or NPC assignments.

## Justice and custody

[Justice/custody directory](docs/justice-and-custody-directory.md) links existing authorities, the [approved five-realm government/legal designs](docs/phase2-government-and-law.md), qualified facility proposals and the single custody register. Unknown jurisdictions, receiving officers and prison destinations stay unknown; no automatic transfers or legal outcomes.

## Guilds and contracts

[Guild/contract directory](docs/guild-and-contract-directory.md) routes existing independent organizations, historical contracts and the [approved guild, voluntary Concord and underworld designs](docs/phase2-guilds-and-underworld.md). Archived branch designs, rank domains, funding and legal authority remain separate; no automatic payouts, licensing or enrollment.

## Dungeons and exploration

[Dungeon/exploration directory](docs/dungeon-and-exploration-directory.md) routes historical sites/section states and the [five approved finite dungeon designs](docs/phase2-dungeons-and-exploration.md), with qualified geography, encounters, hazards and reference-only monster stats. Existing owners retain exploration, inventory and outcomes; no automatic resets, respawns, loot or clearing.

## Magic and combat integration

[Phase2 final summary](docs/phase2-final-integration-summary.md) and [PR8 review](docs/phase2-08-review.md) route the eight-school/combat procedure, original spell/item authorities and five descriptive monster references. Numerical gaps, cost repricing, locked abilities and unresolvedSS stay explicit; design completion grants no spell, usable opponent, recovery, discovery or gameplay activation.

## Property and economy

[Property/economy directory](docs/property-and-economy-directory.md) routes existing property and business owners, payroll/construction/pricing/trade procedures and read-only financial reports. The existing finance ledger stays the single cash authority; no automatic income, payment, valuation or ownership change.

## NPC autonomy and world events

[NPC/assignment retrieval](docs/npc-autonomy-and-world-events.md) and [faction activity directory](docs/faction-activity-directory.md) route existing owners and historical chronicles. Manual communication/time-advance procedures preserve consent, resources and discovery boundaries; proposed clocks/categories create no events or automatic progress.

## Main quest and completion design

[Main quest directory](docs/main-quest-directory.md) routes original quest/evidence owners, protected achievements and unresolved questions. The five-chapter/14-scene ending plan remains proposed; unfilled answers and clue routes require approval and private storage. No story progress, new revelations or automatic completion.

## GM workflow, dashboard and session continuity

[World Bible Phase2 final session handoff](docs/phase2-final-session-handoff.md) records the completed development-session audit and next-chat source routing; no gameplay occurred and the canonical checkpoint/finance ledger are unchanged.

[Operating manual](docs/game-master-operating-manual.md) links all integration systems with targeted retrieval and actual-play update procedures. [World status](docs/world-status.md) documents the read-only reviewed-field dashboard and stale-view checks. Use the empty [END SESSION Codex template](docs/end-session-codex-template.md) and [next-session prompt](docs/next-session-chat-template.md) for future sessions; neither stores another checkpoint or starts gameplay. Mixed-knowledge details still require owner/discovery review.

## Final readiness review

[Post-integration readiness audit](docs/final-readiness-audit.md) records verified main/PR ancestry, gameplay limits, ending/private-storage approvals, financial write-back constraints and safe Day181 reconciliation steps. It is a dated baseline review, not campaign advancement or approval of proposed content.

## Current checkpoint

Session IV ended at **Year 862 Day 277, 16:30** on the southern trade road with the returning caravan. [Checkpoint](state/checkpoint.json) · [Handoff](state/next-chat-handoff.md) · [Chronicle](changes/chronicles/year862-days241-277-ashen-mile.md) · [Session register](state/session4.json).

## Caveat
This is a **curated entity extraction**, not a verified transcription of every historical chat message. The entity set covers major named people, creatures, places, items, quests, factions and core rules. Secondary locations and NPCs remain discoverable in the archived registry and can be promoted into entities on demand, with evidence.

## Character reference sheets

[Approved character-design directory](changes/chronicles/character-reference-design-approval.md) routes to 26 character sheets and anonymous-reference directions. Sheets separate recorded facts from player-approved appearance, clothing and mannerisms; historical and mystery gaps remain explicit. Use these descriptions for consistent image generation.

## Character card artwork

[View the 26 approved character reference portraits](artwork/character-references/README.md), paired with their character sheets.

[View the labeled party card gallery](artwork/player-cards/README.md) for Theron Ashvale, Garrick Vale, Nyx Thorne, and Lyra Moonvale.

[Browse all campaign artwork](artwork/README.md), including family, animal companions, Vaeltharion, and location concepts.

[Living Relationships System](docs/relationship-system-guide.md) routes social rules, scene context, evidence migration and relationship bookkeeping.

[Living Character System](docs/character-registry-audit.md) adds the People of Vellorin atlas directory and selective context retrieval.

## Living World Expansion

Use the [shared event ledger and reconciliation guide](docs/shared-event-ledger.md) for coordinated session outcomes and see the [Living World roadmap](docs/living-world-roadmap.md) for the review sequence.

The [Naming and Identity Registry](docs/naming-conventions.md) derives scoped names from existing owners. Use it to resolve reviewed aliases, check a proposed name, or retrieve naming context for a scene.

The [Living Culture System](docs/cultural-system.md) provides sourced regional and personal context and an editorial diversity audit. Use its explicit design view when developing compatible proposals.

The [Living Agency System](docs/npc-agency.md) provides read-only NPC context, activity checks, and a reconciliation procedure for played decisions.

See the [Living Combat System](docs/combat-system.md) for combat authority,
event reconciliation, injury and mortality, and player-facing combat context.

The [Living Economy System](docs/economy-system.md) links financial owners,
regional market evidence, and the shared-event payment procedure.

The [Living Inventory and Logistics System](docs/inventory-system.md) routes
item, storage, custody and transport evidence for gameplay and reconciliation.

The [Living Magic System](docs/magic-system.md) routes discipline, spell,
certification and research questions to the existing magical authorities.

The [spell and ability registry](docs/spell-registry.md) links individual
magical definitions, proposal sources and actor-specific availability.

[Magical progression and certification](docs/magic-progression.md) covers
evidence, specialized mastery tracks and review of future advances.

[Magical education and spellbooks](docs/magic-education.md) covers scoped
instruction, reading access, qualifications and educational records.

[Magical research and engineering](docs/magic-engineering.md) covers scoped
experiments, artifacts, independent reservoirs and manufacturing evidence.

[Advanced magic and Dragon Magic](docs/advanced-magic.md) integrates the six
Living Magic subphases, historical authority and scene availability checks.

- [Living Ecology System](docs/ecology-system.md) — bestiary, habitat evidence, animal care, hunting and harvesting.

- [Living Mythology System](docs/mythology-system.md) — claim evidence, folklore and historical discovery.

- [Living Religion System](docs/religion-system.md) — religious evidence, consent, services, institutions and rituals.

- [Living Faction System](docs/faction-system.md) — faction authority, diplomacy, concurrent operations and resource ownership.

[Living character progression](docs/character-progression.md) covers individual XP, training and pending Crossroads assessments.
