# Codex instructions — Shadows Over Vellorin
Read `README.md`, `governance/precedence.md`, `state/checkpoint.json`, then use `index.json` to locate **only needed entity files**.
`entities/` is current canonical reference; `archive/` is historical evidence and must not override later approved rulings.
Keep user-locked rulings, player agency, medieval fantasy, Story Mode, fair permanent death, NPC independence and findability.
Keep this repository PUBLIC. Keep unrevealed GM material in separate private storage. **Never treat hidden truths as Theron's knowledge**.
No invented historical travel, finances, animal identities, NPC whereabouts or outcomes. Unknowns stay unknown.
Edit on `lore/*`, `session/*` or `reconcile/*` branches; open PR with evidence. Do not merge without user approval.
When a session ends, update entity records, checkpoint, and changelog together; maintenance never advances in-game time or resources.
Run `python scripts/validate.py` before PR. For new entities, add an index entry with a unique ID and accurate `source_refs`.

Read [permanent narration rules](docs/narration-format.md) before any campaign response. Attribute every spoken line as **Speaker:** "Dialogue"; use functioning independently closed collapsible controls for detailed bookkeeping. END SESSION produces checkpoint and [next-chat handoff](state/next-chat-handoff.md), never further play. Day472 source supersedes older snapshots; preserve unverified gaps.

Apply [permanent character maintenance](docs/character-maintenance.md) during session reconciliation. Reuse existing owners, record sourced named-character and creature references, retrieve relevant context before portrayal or adjudication, and route each played change to its authority. Register eligible artwork in the session queue and record actual image inspection before adoption. Preserve visual continuity and the publication boundary for alternate identities.

For significant gameplay outcomes, resolve rules and state changes before narration. Maintain an ordered session event record and reconcile played changes at END SESSION using the [shared event owner and reconciliation rules](docs/shared-event-ledger.md). Keep private receipts outside the public checkout. Follow the [Living World roadmap](docs/living-world-roadmap.md) one approved PR at a time.

Before introducing a named entity, check the [Naming and Identity Registry](docs/naming-conventions.md) against the relevant party, faction, settlement and recent names. Preserve original spelling, evidenced kinship and identity visibility. Register established names on the existing owner during reconciliation and run naming validation. Use diverse, culturally coherent structures without inferring ancestry from a name.

Consult the [Living Culture System](docs/cultural-system.md), VLCS, and VNIR before creating a significant figure. Vellorin has no default ethnicity, appearance, culture, or religion. Vary humans and other applicable species across places, occupations and social classes. Keep species, heritage, birthplace, upbringing, citizenship and residence distinct. Use concrete physical descriptions and preserve approved artwork and measurements. Culture never establishes a person's beliefs, behavior, skills, consent, or resources.

Use the [Living Agency System](docs/npc-agency.md) to retrieve the acting NPC’s actual knowledge, goals, responsibilities, boundaries and resources before adjudicating. NPCs may refuse and may act independently during authorized play. Preserve persona-specific knowledge, honest cooperation, independent finances and resolved combat outcomes. Keep private agendas out of the public repository, and keep maintenance free of simulation.

### Living combat

Resolve combat mechanics before narrating outcomes. Use the [living combat
system](docs/combat-system.md) to verify action, persona, Defense, damage,
survival abilities, conditions and independent pools. Apply sourced triggers
in order and never retroactively alter rolls or committed damage. Resolve NPC
and companion choices through VLAS, including Garrun's independent command.
Track untreated conditions using actual campaign time and verified rules.
Require mechanical adjudication or established evidence for permanent death.
Reconcile significant combat receipts through the shared event workflow.

### Living economy

Use the [living economy](docs/economy-system.md) to verify ownership, available
funds, exact price, counterparty, and completed exchange before narration.
Keep carried, reserved, estate, business, companion and other funds separate.
Keep private receipts and persona-specific access outside public context.
Resolve independent business activity through VLAS and reconcile significant
payments once at END SESSION. Keep unpaid obligations and valuations outside
cash and preserve historical gaps without inserting balancing transactions.

### Living inventory and logistics

Use the [living inventory system](docs/inventory-system.md) to verify
ownership, custody, quantity, actual access and condition before narration.
Record completed changes once at END SESSION alongside affected owners.
Preserve magical storage, private loadouts, independent possessions and
unknown measurements. Apply only sourced rates, restrictions and outcomes.

### Living magic

Use the [living magic system](docs/magic-system.md) to find original owners.
Verify spell knowledge, mastery, certification, scene access and costs
independently before narrating effects. Preserve each mana pool and persona
restriction. Apply eligible base discounts once and retain quoted effective
prices. Research, study, taxonomy and proposals grant no practical ability.

Use the [spell and ability registry](docs/spell-registry.md) to distinguish
source definitions, proposal evidence, individual capability and actual
scene availability. Preserve quoted tariffs, original owner scopes and
the permanent mortality rules when auditing prospective abilities.

Use the [magical progression rules](docs/magic-progression.md) to verify
actual training, access, elapsed time and demonstrated scope. Keep theory,
physical practice, mastery, certification and character progression separate.
Reconcile each evidenced advancement once through its owner and shared event.

Use the [magical education rules](docs/magic-education.md) to verify separate
academic, practical, licensing and inventory evidence. Check reading
permissions, existing instructors, actual availability and approved terms.
Reconcile only actual educational outcomes through their original owners.

Use the [magical engineering rules](docs/magic-engineering.md) to distinguish
research, test evidence, prototype, scoped certification and physical production.
Retain versioned equipment owners, finite independent pools and actual costs.
Reconcile each evidenced outcome once through its original owner and shared event.

Use the [advanced magic rules](docs/advanced-magic.md) to verify exact scene
availability, persona, tested compatibility, distinct resource channels and
source-specific limits. Preserve individual dragon agency and forms, voluntary
bonds and original acquisition and certification evidence.


### Living ecology

Use the [Living Ecology System](docs/ecology-system.md) for sourced species,
individual, habitat, observation and population references. Leave uncertain
biology and numbers unresolved. Preserve actual animal ownership, custody,
care, companionship, training and availability. True Dragons and sapient
people retain independent agency. Evaluate observed behavior before combat
and verify presence, legal access, condition and yield before hunting or
harvesting. Reconcile significant ecology changes once with original owners.
Maintenance never advances ecology clocks or creates encounters or materials.


### Living mythology

Use the [Living Mythology System](docs/mythology-system.md) for exact claims,
provenance and the acting persona's documented knowledge. Preserve competing
accounts, unresolved facts and player agency. Use original geography, ecology
and magic owners for actual sites, creatures and effects. Keep confidential
truth and discovery receipts outside the public repository. Reconcile each
significant verified discovery once with the original owners.


### Living religion

Use the [Living Religion System](docs/religion-system.md) for sourced practice,
affiliation, knowledge, institutional standing, authority, and rituals.
Preserve individual consent and private beliefs. Verify exact effect, magical
certification and costs independently. Reconcile actual services, donations
and significant religious activities through original owners.


### Living factions

Use the [Living Faction System](docs/faction-system.md) to verify leadership,
decision authority, separate resources, political jurisdiction and consent.
Resolve independent operations through VLAS with actual elapsed play time and
available capacity. Keep intelligence and reputation scoped to the observer
and persona. Reconcile significant events once with their original owners.

### Living underworld

Use the [Living Underworld System](docs/underworld-system.md) for abstract
fictional adjudication. Retrieve the current persona, observer knowledge and
actual commitments. Separate affiliation, conduct, recognition, legal status
and reputation. Suspicion establishes neither identity nor guilt. Require
evidence, jurisdiction and a competent decision for legal consequences.
Respect Day 61 salvage rights and restrictions, VLILS provenance, title and
custody, and VLEcS actual transactions. Preserve independent motives,
resources and relationships, including peaceful responses. Never auto-start
operations or advance clocks. Keep GM information private. Reconcile each
significant change once at END SESSION. Maintenance advances no time.

### Living guilds

Consult [VLGS](docs/guild-system.md) for the acting persona, actual Guild,
branch, membership, credentials, qualifications, reputation and commitments.
Keep rank, level, combat capability, professional qualifications and magical
mastery separate. Preserve historical accomplishments and intentional
concealment. Advancement requires an evidenced institutional decision.
Duskiel remains an ordinary E Rank member. Garrun leads Crossroads independently.

Respect independent practitioners, actual staff authority, facilities, time,
resources and local service availability. Guild discipline grants no civil or
criminal powers. Apply fees and commissions only to their documented scope.
Keep individual and company ownership separate. Reconcile each significant
change, reward and deduction once. Guilds may act independently in authorized
play. Maintenance advances no clock or campaign time.

### Living quests

Use [VLQS](docs/quest-system.md) to retrieve the relevant owner and the
acting persona’s actual knowledge. Ground opportunities in real needs,
relationships, locations and circumstances. Preserve ordinary work, favors,
peaceful alternatives, partial outcomes and withdrawal. Keep proposals
inactive and undiscovered facts private. Respect agreed obligations and
salvage rights. Keep resolution, verification, payment and closure separate.
Preserve individual accounts. Reconcile each significant outcome, award
and deduction once through its original owner and the shared event ledger.

Garrun directs Crossroads. Duskiel is an ordinary member. Let NPCs and rivals
act independently with supported authority, resources and elapsed play time.
The Legion cannot automatically resolve player work. Maintenance advances
neither quest clocks nor campaign time.

### Living travel

Follow [VLTS](docs/travel-system.md), the travel procedure, atlas, actual transportation records and campaign calendar. Never infer precise distances or universal speeds. Verify direction, jurisdiction, access, weather, season, terrain, available supplies, animal suitability, independent wagon limits and actual costs. A plan or ETA never establishes departure, arrival or elapsed time. Do not invent stock, damage or recovery.

During play use the approved Year 861 road rule once per meaningful segment. Establish conditions before rolling and keep the first result, including uneventful travel. Never force encounters or combat. Keep the alternate d20 comparison inactive.

Garrun leads Crossroads. Respect independent NPC decisions, Duskiel’s ordinary wandering and concealed capabilities, Venom’s restrictions and separately authorized, finite Legion work. Subjective thought never accelerates the road. Reconcile actual journey outcomes, concurrent resources and calendar intervals once. Maintenance advances nothing.

### Living culinary system

Use [VLCyS](docs/culinary-system.md) for scoped recipes, techniques and
read-only preparation assessments. Verify the active persona, recipe access,
competence, workspace, title, available inputs and authorized time separately.
Garrun directs company staffing. Preparation plans and prospective recipes create
no items, effects or clock changes. Resolve uncertain cooking through the sourced
d20 workflow. Reconcile actual outcomes once through the original owners and
shared events. Keep unrevealed recipes and private receipts outside the public
repository. Review demonstrated culinary competence independently from rank and book
access. Use original lot, workstation and scheduling evidence before staging work.
Record portions through inventory and review each diner's consent, dietary
evidence and experience independently. Route significant meal effects to the
condition or relationship owner. Review commerce and catering with original
accounts, suppliers and station assignments. Require scoped certification,
actual batch and serving receipts, and finite pools for culinary effects.
Keep historical projections and independently reviewed closure claims distinct
from gameplay.

### Unified session workflow

Use [Living World sessions](docs/living-world-sessions.md) and the [release authority map](docs/living-world-release.md). START SESSION verifies current main, precedence, checkpoint, handoff, active persona, actual resources, party, relationships, appointments, rules and unresolved evidence. Resume exactly where play stopped. Use the compact local GM handoff and current scene, then retrieve only needed mechanics and owners. GM access never establishes character knowledge. Do not publish private links, receipts, secrets or unrestricted generated context.

Resolve each meaningful action against available resources, consent, identity, rules and one physical clock. Preserve dice, independent activity and explicit player choice. END SESSION stops play immediately. Capture the final instant, chronology, all owner changes, uncertainties, private review and both handoffs before implementation. Verify complete shared-event batches in isolation. Use a dedicated session branch, run validation and open a PR for player review. Never merge or resume play automatically.

### Session 3 standing play instructions

Use genuine random dice for uncertain actions. Show rolls, modifiers, DCs and consequences. Track initiative, turns, defense, injuries, damage and expenditure. Preserve failures. Routine mastered work can proceed without a roll. Never reconstruct missing rolls.

Give the protagonist natural routine speech. Theron is analytical, confident, reserved and sometimes sarcastic. Duskiel is playful, witty, sociable and affectionate. Venom is serious, intimidating and economical. Leave major choices, declarations, commitments and sensitive disclosures to the player. Preserve independent memories, objectives, disagreement and consequences. Never grant persona knowledge by association. Maintain Venom’s direct magic restrictions.

During authorized play, automatically pursue compatible unfinished research and eligible mental training alongside other operations on one physical clock. Raze analyzes and Aegis monitors and protects within consciousness. Theron validates practical work. Actual qualified personnel handle physical tasks. Simulation cannot supply unknown external facts. Respect finite communication, recovery and travel. Closure performs no work.

### Session IV continuation

Use compact collapsed categories, changed values and one consolidated tool-backed dice table per operation. Report qualifying XP immediately and announce each level. Check the Day 277 migration and exclude absorbed activities. Garrun commands independently. Never deploy the Legion for personal or company missions without explicit authorization.
