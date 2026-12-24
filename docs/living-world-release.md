# Living World Expansion · Phase V review

The integration branch follows #95. Phase IV has merged. This release
requires player review, merge and independent verification of main before
the expansion can be called complete. The framework routes existing evidence.
It cannot supply an absent observation, grant permission or certify a proposal.

## Quick start

Run from a trusted checkout. Install the repository's development and Worldforge
requirements and run `npm ci` in `tools/atlas-viewer` first.

```sh
python scripts/campaign_context.py --gm --handoff
python scripts/campaign_context.py --gm --level 1
python scripts/campaign_context.py --gm --level 2 --participant garrun-flintbeard
python scripts/campaign_context.py --gm --level 3 --section travel
python scripts/campaign_context.py --gm --level 4 --find chandlers-house
python scripts/campaign_context.py --gm --level 4 --find 'Ward Sense'
python scripts/campaign_context.py --gm --level 4 --find persona:venom
python scripts/campaign_context.py --gm --level 5 --section businesses --filter location=brackenford
python scripts/campaign_context.py --gm --level 5 --section properties --filter 'status=Unpurchased offer'
python scripts/campaign_context.py --gm --level 5 --section history --filter period=year862
python scripts/campaign_context.py --level 5 --section characters --filter organization=crossroads-company
python scripts/campaign_context.py venom --topic travel --travel-section time --travel-subject current
python tools/atlas-viewer/server.py --gm
```

Use the printed **private GM link** for the generated campaign reference
page. Keep the terminal, link and copied handoff private. For a player
directory run without `--gm` and open `/campaign`. The existing atlas at
`/` and character gallery at `/people` have return links. Everything binds
to loopback. Do not proxy or publish the GM server. The temporary access
key travels in a URL fragment, is removed on load and is used in memory
for authorization. Reloading drops access. Restart after changing sources
to rebuild both cached catalogs and invalidate the link.

The dashboard shows the active checkpoint and essential values first.
Open individual sections for appointments, objectives, equipment, policy,
party and balances. The GPT handoff is a copyable, generated one-page text
view. The [last narrative handoff](../state/next-chat-handoff.md) remains
the authored session record. Neither output writes campaign data.

| Level | Retrieval and boundaries |
|---|---|
| 1 | Compact startup from checkpoint, latest handoff path, standing rules, current resources, persona, party and obligations. Verify main separately. |
| 2 | Scene with resource pools, capability references and directed player-known relationships for supplied participants. A participant query never establishes presence. |
| 3 | System guide and filtered routes to its owners. See the section names in Level 5. |
| 4 | One exact stable ID, canonical label or VNIR alias. Ambiguity returns choices. Dossiers include original references, evidence status and unknowns. |
| 5 | Search by ID, name, alias, tags or indexed fields. Use repeated `--filter FIELD=VALUE` for intersections, `--exact` for exact names and `--offset 30` for the next page. |

GM mode is explicit for the new levels. Without it Levels 1–2 withhold
the checkpoint and Levels 3–5 use the player-reviewed catalog. The existing
actor/topic CLI is a local adjudication tool. Do not forward its entire
output to a player. Use the original exact grants for actual scene disclosures.

## Authority map and implementation register

The [roadmap](living-world-roadmap.md) records dependencies. The following
map covers the two foundations and 22 implementation PRs, including this
review. Only the listed owners receive supported played writes. Consumers
reference those writes through stable IDs, transactions or linked events.
The journal, generated handoff and search catalog never own campaign facts.

| Review | System and write authority | Consumers and update boundary |
|---|---|---|
| Foundation | VLCS individual character and creature files, state/characters forms, access and artwork manifests | Appearance, identity, current assessments and equipment links feed the public directory and combat. Use [character maintenance](character-maintenance.md) for accepted updates. |
| Foundation | VLRS state/relationships registry, directed records, profiles, groups and events | Preserve observer, recognition, knowledge, compatibility, changes and consent. A party result alone changes no score. |
| #75 | Shared events, state/events registry and external private receipts | Coordinate event IDs, actor, public persona, chronology, source, ownership and unique claims. Domain records own applied effects. |
| #76 | VNIR index.json, entity names, approved aliases and state/naming publication policy | Name resolution, cultural portrayal and registration. Similar names stay separate. |
| #77 | VLCuS culture evidence and character owners | Read regional context during portrayal. Heritage alone establishes no individual belief. |
| #78 | VLAS agency, commitments and responsibility records | Reserve people and resources once over the physical interval. Independent progress needs permission and evidence. |
| #79 | VLCoS character, creature, condition and pool owners | Resolve sourced outcomes, injury and mortality before narration. Link actual consequences to quests and inventory only with independent evidence. |
| #80 | VLEcS state/finance-ledger.json, state/dsi-finance-ledger.json and state/economy references | Integer CP postings, accounts, prices, obligations and receipts. Separate company, personal, institutional, historical and unresolved AC balances. |
| #81 | VLILS entities/items, individual inventories, locations, state/inventory references | Actual stock, title, custody, equipment, condition and container occupancy. Reference financial transactions and verified transfers once. |
| #82 | VLMS discipline registry and original magic authorities | Taxonomy routes queries without granting knowledge. |
| #83 | VLMS spell registry and original tariff owners | Casting, eligibility and persona checks. Keep original unresolved costs unknown. |
| #84 | VLMS progression references, theron-skills and individual owners | Separate XP, general level, skill, mastery, certification, rank and professional qualification. |
| #85 | VLMS education references and individual book owners | A title, a physical copy, access, reading, mastery and teaching authority have distinct evidence. |
| #86 | VLMS engineering references and project, workshop, item and blueprint owners | Keep theory, experiment, prototype, tested scope, certification, production and sale separate. |
| #87 | VLMS advanced references, individual dragons, constructs and spirits | Check forms, affinity, consent, bonds, concentration and independent reservoirs. |
| #88 | VLES bestiary, lineage registry, habitat and creature owners | Separate species existence, individual stats, local populations, observations, mortality and material recovery. |
| #89 | VLMyS mythology registers and claim owners | Historical testimony, beliefs and confirmed observations keep separate provenance. |
| #90 | VLReS religious authorities and individual commitments | Practice, access and consent require evidence. No inferred faith or divine intervention. |
| #91 | VLFS entities/factions and state/factions references | Authority, jurisdiction, personnel, clocks, contracts and limited alliances feed operations and employment. |
| #92 | VLUS restricted intelligence, persona and operation owners | Keep knowledge, criminal reputation, evidence and property title specific to the observer. |
| #93 | VLGS branch, membership, rank, contract and qualification authorities | Check eligibility and actual terms. Route covered commissions and eligible student tithes to finance once. |
| #94 | VLQS entities/quests, original contracts and proof owners | Discovery, acceptance, objectives, verification, payment and closure are separate. Protect hidden objectives and independent choices. |
| #95 | VLTS world-geography, travel-routes, atlas, transport and calendar owners | Verify direction, mode, access, stock and actual time. One authorized road check per meaningful segment under the Year 861 rule. |
| #96 expected | Phase V campaign_context, campaign_library, session_bridge and loopback viewer | Read-only projections, startup, closing, owner verification and regression coverage. Review branch only. |

The [checkpoint](../state/checkpoint.json) owns current location, status,
date, time, persona, current character values and resource snapshot.
The [calendar](campaign-calendar.md) is the physical time authority.
[Chronicles](../changes/chronicles) preserve played history. A historical
mechanic remains historical unless adopted. Follow [precedence](../governance/precedence.md)
for conflicts. Explicit corrections and actual played outcomes come first.
Record unresolved conflicts in [open verifications](../state/open-verifications.md).
Approved designs, proposed material, experiments, certifications, superseded
versions and confidential observations have separate scopes.

Culinary plans join the existing inventory, economy, agency, calendar, magic,
character and relationship authorities. The culinary module owns definitions
and reviews. A played outcome uses the original owner and shared event.
[Culinary guide](culinary-system.md)

## Directory coverage and interpretation

The source index holds 285 characters, 104 creatures, 185 locations including
20 route entities, 43 items, 31 factions, 58 quests, 102 mechanics and 21 rules.
Of 829 records, 825 are GM references. Four GM-secret owners remain outside
both new catalogs. Search uses the original stable ID for entity owners and
qualified keys for subordinate records. Related rows point to their evidence.
Counts across sections overlap and cannot be added as unique assets.

- VLCS projects 232 reviewed profiles. VLRS has 295 profiles, 55 relationships,
  29 events and one group. VNIR independently reviews 247 names and personas.
  Public portraits require the correct approved association. Missing portraits
  remain neutral. Existing art review and gallery routes are retained.
- Locations join the player atlas by matching owner and feature ID. Only
  discovered, historically known or partially explored atlas features enter
  the journal. Retain placement status and actual geometry. Follow the atlas
  for layers, roads and route planning. No inferred coordinates.
- The business section has 30 routes, including 14 parent-scoped services,
  service and financial references, independent traders and establishment
  records. Consult the parent for owner, staff, services, stock and prices.
  An estimated profit or available premises creates no receivable. The
  Gentle Bloom remains Elira's. The 11 property routes include three
  unpurchased offers. Chandler's House retains its deed, workshop, cellar,
  ward, conditional access and annual obligation. Unknowns stay unknown.
- Inventory, storage, animals, vehicles, botanical collection, research and
  songs lead to original records. Keep actual loads apart from limits,
  Barrow apart from company animals, and design rights apart from manufactured
  wagons. Duskiel's forty numbered songs remain separate from books and
  musical equipment. A current listing does not move a stored item.
- Use `persona:theron`, `persona:blackscale`, `persona:duskiel` and
  `persona:venom` in Level 4. These are private comparisons. Verify
  demonstrations, audience and exceptions independently. S+ recognition
  where established does not transfer to Duskiel's public E rank or Venom's
  unverified public rank. Duskiel remains an ordinary member. Venom can use
  approved enchanted equipment and passives within scope. Keep the direct
  spellcasting, transformation, flight, Legion and bard restrictions.
- The nine-member Crossroads Company remains under Garrun. Independent actors
  retain their own money, commitments and ability to decline. The Legion closes
  at 89, comprising 87 extracted and two mana-born. Check actual directives,
  permissions, availability and range. No automatic protection or reward.
- Ashvale remains under delegated management with Tomas and council authority.
  Keep the Fellowship, Aric's Sword Academy, Sacred Healing Academy, Dawnbreaker,
  Dragon Combat Institute, Grand Magical Library, Expedition Survival Institute,
  Exploration and Cartography Bureau, Research Consortium, Botanical Division
  and Dragon Slayer Academy within their original mandates and accounts.
  Search institutional references under organizations and their source owners.
  A management or teaching role conveys no personal right to the treasury.

## Magic and prospective work

The spell registry holds 197 definitions, comprising 182 established,
12 historical, two unresolved and one experimental. This count does not
establish the player's learned spells. The [candidate catalog](../state/magic/proposal-catalog.json)
contains 247 candidate references and 57 book titles. Of the candidates,
233 are deferred, 13 need revision and one was rejected. The draconic
review covers 20. The engineering review covers 44 including related
disciplines, while the engineering group alone contains 40. These reviews
overlap the candidate set. The [recovered extract](../archive/magic-proposals/living-world-08b-handoff-extract.md)
preserves names and titles. Full original mechanics remain unavailable.
The 28 quest proposals and alternate travel d20 remain inactive. The
directory groups 332 proposal references including rejected material.

Use personal, staff, blade, armor, equipment, artifact, wagon, storage,
Shadow Realm, spirit and construct pools independently. Verify draw,
receiver capacity and loss before transfer. Reject circular creation and
double charges. Apply 40% only to eligible ordinary personal base tariffs.
Never reapply it to quoted effective costs or invent rounding. Thought
Acceleration remains 6× subjective cognition at 40 personal MP. Ten minutes
is recovery. Verify duration separately. Eternal Mind adds no certification.
The 28 dragon references preserve individual forms and agency. Keep true
dragons, drakes, wyverns and Dragon Slayers distinct. Initiation and donor
consent remain mandatory where established. Knowledge grants no transformation,
Ultimate or Supreme ability. Preserve Raze, Aegis, Caelrix, guardians and
independent spirits separately.

## Continuity queue

| Review | Required evidence before resolving |
|---|---|
| Finances | Original transfers and period details for unitemized bridges, AC conversion and outstanding rentals. Do not post synthetic differences. |
| Identity and species | Resolve aliases, horse title and veterinary evidence, incomplete lineage, individual dragon leads and missing observations against the original owner. |
| Advancement | Level 13 and 16 HP and MP decisions, original spell tariffs and missing candidate mechanics, scoped prototype and certification evidence. |
| Investigations | Keep Forgotten Custodian distinct from Gilded Triad. Preserve Original Wardens, Return Custodian Seven, Expedition 47-B, Crown Black Ledger and Crescent Concord as separate leads. No inferred culprit or conclusion. |
| Travel | Underhill, route distances, reverse access, historical wagon charge and unsupported seasonal details remain unverified. |
| Relationships | Check exact observer, persona, consent and private boundaries outside the public checkout. No automatic adjustment from shared activity. |

The pre-existing quest framework still has 18 pending answer approvals and
14 unfilled clue routes. These are evidence gaps, not authority to populate them.

## Validation and maintenance

Follow the [session workflow](living-world-sessions.md) for START SESSION,
turns, END SESSION and implementation. The new tests join actual subsystem
helpers with synthetic evidence only. Cases A–L cover Guild settlement,
independent work, combat and an objective, purchase and custody, rental,
experimentation, travel, simultaneous work, directed perception, a limited
agreement, persona separation and rejected multi-owner batches. Publication
requires complete domain validation plus shared-event verification.

```sh
python scripts/validate.py
python -O scripts/validate.py
python scripts/validate_characters.py
python scripts/validate_relationships.py
python scripts/migrate_relationships.py
python scripts/validate_names.py
python scripts/validate_maps.py
python -m unittest discover -s tests -v
python -O -m unittest discover -s tests -p test_campaign_release.py
(cd tools/atlas-viewer && npm test)
```

The viewer uses native disclosure controls, DOM text nodes, server-side
filtering, bounded pages, separate in-memory indexes, on-demand dossiers
and no generated private files. The browser suite covers atlas, people
and campaign pages at desktop, tablet and mobile widths. Keep access
tokens, private receipts and generated GM pages out of CI logs and builds.
The repository is public by design. UI controls cannot protect information
already committed to Git. Keep new secrets in separate private storage.

After approval check the actual merge on GitHub, compare the approved tree
and authoritative state on main, inspect Actions, rerun these commands,
verify both disclosure scopes and regenerate the handoff. Report any
difference before resuming play. No campaign change follows from release.
