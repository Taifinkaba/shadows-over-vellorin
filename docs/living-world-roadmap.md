# Living World Expansion roadmap

Phase IV is complete through PR #95. Phase V is awaiting player review and independent post-merge verification. Each entry is a separately reviewed PR. Preserve VLCS, VLRS, and the authoritative owners listed in the [event foundation](shared-event-ledger.md). See the [release and ownership map](living-world-release.md) for the integration audit.

| PR | Phase and system | Status | Depends on | Validation | Design decision to resolve |
| --- | --- | --- | --- | --- | --- |
| 01 | I · Shared events and reconciliation | Merged in #75 | Current campaign owners | Schema, staging, idempotency, privacy and preservation | Incremental migration beyond the scoped private export |
| 02 | I · VNIR, Naming and Identity Registry | Merged in #76 | 01, VLCS, VLRS | Stable IDs, unresolved matches, observer visibility | Alias collision and intentional anonymity policy |
| 03 | I · VLCuS, Living Culture System | Merged in #77 | 01–02 | Sourced cultural references and separation of individual traits | Scope of cultural versus regional authorities |
| 04 | I · VLAS, Living Agency System | Merged in #78 | 01–03 | Independent clock triggers, causality and player choice | Approval model for autonomous resolutions |
| 05 | II · VLCoS, [Living Combat System](combat-system.md) | Merged in #79 | 01, 04, VLCS | Pools, outcomes, mortality and replay prevention | Supported combat modes and evidentiary limits |
| 06 | II · VLEcS, [Living Economy System](economy-system.md) | Merged in #80 | 01, 04 | Integer CP, transfers, account separation and cash-flow checks | Regional accounting granularity |
| 07 | II · VLILS, [Living Inventory and Logistics System](inventory-system.md) | Merged in #81 | 01, 06 | Custody, duplicate transfers and capacity | Treatment of unknown quantities and bulk stock |
| 08A | II · VLMS, [Magical Taxonomy and Authority](magic-system.md) | Merged in #82 | 01, 05, 07 | Sources, discipline boundaries and protected context | Approve scoped classifications |
| 08B | II · VLMS, [Spell and Ability Registry](spell-registry.md) | Merged in #83 | 08A | Sourced spells, overlap, costs and proven scope | Recover original per-candidate mechanics |
| 08C | II · VLMS, [Progression, Mastery and Certification](magic-progression.md) | Merged in #84 | 08B | Separate progression, mastery and practical approval | Define advancement evidence |
| 08D | II · VLMS, [Education and Spellbooks](magic-education.md) | Merged in #85 | 08C | Educational access, texts, tutoring and institutions | Review forms and qualifications |
| 08E | II · VLMS, [Research, Enchantments and Engineering](magic-engineering.md) | Merged in #86 | 08C–08D | Prototypes, creation and independent equipment pools | Scope certification and costs |
| 08F | II · VLMS, [Advanced Magic, Dragon Magic and Integration](advanced-magic.md) | Merged in #87 | 08A–08E | Draconic progression, spiritual effects and system integration | Review advanced evidence and limits |
| 09 | III · VLES, [Living Ecology System](ecology-system.md) | Merged in #88 | 03–04, 07, 08F | Species authority, effects of time and information limits | Observation and population resolution |
| 10 | III · VLMyS, [Living Mythology System](mythology-system.md) | Merged in #89 | 02–03, 08F, 09 | Provenance and myth versus confirmed event | Competing traditions and uncertainty |
| 11 | III · VLReS, [Living Religion System](religion-system.md) | Merged in #90 | 03–04, 10 | Provenance, discovery and agency | Worship and relationship boundaries |
| 12 | III · VLFS, [Living Faction System](faction-system.md) | Merged in #91 | 04, 06–07, 11 | Clock evidence, resource ownership and concurrent operations | Cross-faction conflict adjudication |
| 13 | III · VLUS, [Living Underworld System](underworld-system.md) | Merged in #92 | 12 | Private operations, discovery and custody | Publication-safe intelligence levels |
| 14 | IV · VLGS, [Living Guild System](guild-system.md) | Merged in #93 | 05–07, 12 | Contracts, ranks, fees and reward uniqueness | Promotion and authority boundaries |
| 15 | IV · VLQS, [Living Quest System](quest-system.md) | Merged in #94 | 04, 12, 14 | State transitions, clue gates and reward replays | Conditions for branching and closure |
| 16 | IV · VLTS, [Living Travel System](travel-system.md) | Merged in #95 | 07, 09, 15 | Atlas, time, supplies and encounters | Travel uncertainty and encounter triggers |
| 17 | V · [Integration, campaign UI and GPT context](living-world-release.md) | Implemented on review branch | 01–16 | End-to-end regression, privacy and accessible UI | Presentation scope and release criteria |

## Final nine-stage integration wave

PRs #101–108 are merged with passing validation. They cover validation and Elira’s correction, calendar, celestial cycles, cultural calendars, climate, weather, seasonal life, and clothing and exposure. The ninth stage combines their existing owners in the [final Living World integration](living-world-integration.md). Release completion requires player approval, merge, and passing post-merge validation.

## Living Culinary System

The [culinary guide](culinary-system.md) defines shared contracts for six
separately reviewed PRs. After the foundation lands, education, equipment and
meal experience may proceed independently with coordinated shared-file edits.

| PR | Scope | Depends on |
| --- | --- | --- |
| 01 | Foundation, classifications, recipe registry, planning, sourced checks and scoped context | Existing Living World owners and Session V reconciliation |
| 02 | Culinary education, training, familiarity, books and qualifications | Culinary PR 01 |
| 03 | Ingredients, equipment, storage and processing | Culinary PR 01 |
| 04 | Preferences, dietary needs, hospitality and meal experience | Culinary PR 01 |
| 05 | Scope pending player review | Culinary foundation |
| 06 | Historical migration, magical meals and interface expansion | Approved preceding culinary reviews |
