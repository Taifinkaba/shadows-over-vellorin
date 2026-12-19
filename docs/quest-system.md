# Living Quest System • Phase IV, 15

## At the table

Begin with an inhabitant's need, a specific observation or a personal goal.
Retrieve the [current checkpoint](../state/checkpoint.json), the relevant
owner and the acting persona's actual knowledge. Present the opportunity in
ordinary dialogue. A conversation, discovery, favor or day's work can stay a
small scene. Never create a journal entry just because an NPC spoke.

1. Check the origin, place, people, current conditions, authority and available
   means. Ask what changed to make this opportunity possible. A guild, farm,
   business, household or expedition can have very different needs.
2. Let the player or authorized leader accept, negotiate, decline or move on.
   Establish required results, optional work, proof, timing, costs, property,
   cancellation, compensation and verification. Preserve the opening offer.
   A supported verbal agreement can suffice.
3. Resolve actions through existing rules. Record actual observations before
   interpretation. Preserve contradictory accounts. An agreed refutation,
   peaceful settlement or recovery without confrontation can satisfy the work.
4. Check the required objectives. Resolve partial terms, evidence, review,
   actual transactions, outstanding obligations and closure separately.
5. Record significant effects once with the [shared ledger](shared-event-ledger.md).
   Reconcile original owners at END SESSION. Keep undiscovered facts and
   private receipts outside this public checkout. Never simulate during maintenance.

### Generating opportunities

Use scripts.quests.opportunities only during authorized play. Supply Need
records supported by situation-specific sources. The caller checks that the
origin is able and willing, that the cause is current, and that the local
economy, available workers, stock, permissions, political situation and
environment support the opportunity. Consider seasonal work, creature
populations, emergencies, faction goals, prior relationships and discoveries.
The generator selects current local needs, checks availability, source
coverage and predecessor evidence, then returns unaccepted candidates.
No random category roll or scheduled board refresh creates work. A follow-up
needs its own identity, cause, decision and terms. Declining a sequel never
reopens an earlier settlement.

Guild work also passes [VLGS](guild-system.md) review_offer against the
actual issuer, administrator, employer and available board. Continue using
the original funding and risk rules. Check agreement-specific eligibility
through VLGS. Credentials, professional skill, equipment and authorized
party participation can matter independently of rank. Keep F through S+
and supported intermediate labels as recommendations where applicable.
Assess hazards, personnel, expertise, information, time and possible losses
separately from advertised rank and compensation. No universal barrier or
guaranteed success follows a label.

For private employment check local terms, ability to pay and applicable law.
Ordinary lawful work needs no universal Guild registration. Meals, lodging,
repairs or a professional introduction can be the entire consideration.
Personal help can be unpaid. Verify personal boundaries and voluntary choices.
An act of kindness creates no automatic trust, loyalty, romance or experience.

### Agreements and progress

The [field dictionary](../state/quests/schema.json) describes private records
and recognized categories. Keep unknown values unknown. Use stable indexed
references. Store undisclosed motives, hidden opportunities and confidential
objectives only in authorized private storage. Never impose them as secret
mandatory work. A request to rescue someone does not silently expand to
retrieving their cargo.

The immutable objects in scripts.quests are temporary projections. EDGES
defines permitted changes. An edge never initiates an event. Review actual
authority, willingness, elapsed time and evidence before supplying decisions.
Each Step binds an event ID to the quest, action, actor, campaign minute and
source set. Use agency.tick for exact campaign timestamps. Discovery can
precede review or negotiation. Acceptance records participants and specific
terms. Active work requires a separate start. Amendments require agreement,
new evidence and preservation of played work. Keep prior terms for review.

Use progress for qualitative observations. Use resolve for supported solutions,
including proof, prerequisite objectives, actual quantities and worked time
where applicable. A required objective cannot depend on an optional one.
Leave unsupported findings unresolved. Partial resolution needs its own agreed
settlement. A favor can close with no submission or money. A formal contract
can require submission, verification, authorization and payment in sequence.
Close only after checking all obligations including returns and noncash benefits.
Do not retry an already applied objective under another event ID.

Record the exact anchor when terms establish a clock. For a relative deadline,
derive the due minute from that anchor, never from the first rumor by default.
An estimate alone cannot expire work. Use evidenced triggers for seasonal or
event-based deadlines. Missing a deadline can prompt renegotiation, extension,
reassignment, changed conditions or no effect. Never impose automatic failure,
loss of standing or a monetary reduction. Respect agreed withdrawal terms.

### Independent participants

Use VLAS transition or VLFS verify_operation through independent for actual
NPC work. Check the opportunity, participants, expertise, conflicting schedules,
resources, interruptions, elapsed work and outcome evidence. Use the same
assignment owner for rival acceptances and reject stale concurrent attempts.
An exclusive opening can be taken by someone else. Shared opportunities may
remain available under their own terms. Never auto-remove attractive jobs.

[Garrun](../entities/factions/crossroads-company.md) directs contract selection,
negotiation, assignments and tactics independently. Duskiel is an ordinary E
member. Use actual participants, including temporary specialists, rather than
paying an entire roster. The [Iron Vultures](../entities/factions/iron-vultures.md)
may compete, cooperate or decline. Rivalry establishes neither guilt nor combat.

The [Legion](../entities/mechanics/shadow-legion.md) retains its 89-member
roster, original commands and exceptions. Keep Forgotten Fortune, Shady
Salvage, Launder, The Aftermath, Running Jackal, Factor and Shepherd's Fortune
consequences distinct. They confer no automatic investigation result, quest
completion, combat support, extra reward or unrelated recovery.

### Accounts and effects

Use scripts.quest_rewards.account for authorized settlement in integer CP.
Record the offered amount, accepted amount, actual outcome and approved amount
separately. Pass each paid expense once with its category and agreed refund.
Receipts are actual amounts after commission, including advances. The statement
separates what the employer still owes from cash retained after costs. Expenses
already paid by participants never reduce the employer's obligation a second
time. Item valuations, refundable sureties and hoped-for sales are not income.

Use [VLEcS](economy-system.md) and the VLGS settlement calculator. The
Wayfarers 10% policy applies only to a verified covered basis on registered
work. Use the documented partial basis for partial work. DSI's 25% applies
only to actual eligible student net mission income after legitimate deductions.
Retain historical rates. No independent job inherits either deduction. Verify
other obligations through their owners. Never assume the advertised reward
is the taxable basis. Reconcile fractional CP or ambiguous terms before posting.

Record agreed allocations by owner and source. Equal shares, role fees,
reimbursements, individual payments and company reserves depend on the actual
agreement. No implicit transfer of companion assets. Withhold closure until
outstanding receipts and nonmonetary obligations are resolved.

Use check_effects against original authorized awards. Count a combat or
discovery XP basis once per recipient through the original progression owner.
Do not award levels, mastery, qualifications or outstanding Level 13 and 16
HP or MP benefits automatically. Both attribute awards were settled on Day 277. Access to a lesson or a book grants no expertise. Use [VLILS](inventory-system.md)
and [Day 61 salvage](../entities/mechanics/shady-salvage.md) to establish
custody and separate title. Preserve lawful salvage rights. Check contract
returns, employer and third-party claims, disputed property, abandoned goods,
protected evidence and personal gear. No automatic title or sale. Pass original
inventory lot IDs across simultaneous recoveries.

### Reconciliation and visibility

Use stable business IDs for claim bases, including objective IDs, original
inventory lots and recipient-specific XP awards. Use the original VLGS claim
for a registered payment, commission or tithe. Reconcile only fresh confirmed
private events against the original before and after snapshots. For a Guild
quest with a distinct contract number retain the original contract identity
for financial reconciliation. Never manufacture an event for a historical
reference. Check private transactions and evidence with their actual owners
before calling the helpers. They validate caller-supplied evidence and cannot
authenticate its meaning or issue payments.

The [board and journal](../scripts/quest_context.py) share the campaign's
initially closed details panels. render accepts scoped queries and produces
escaped HTML. Use build_context with topic quests and quest_query specifying
section plus an exact subject or region. Boards require a region and an
explicitly reviewed available Card. Personal queries require a matching
(persona, Card) grant, including exact wording and current status. Never pass
raw quest objects or private truth. The [reviewed excerpts](../state/quests/references.json)
are bound to their owner fingerprints and grant no discovery. Empty output
means no authorized disclosure. For example, this query has no automatic
postings.

```sh
python scripts/campaign_context.py duskiel --topic quests --quest-section board --quest-region caelthorne
```

Use journal for all permitted fields or narrow to active, guild, independent,
personal, company, investigation, research, completed, history, terms, primary,
secondary, deadline, eligibility, progress, evidence, verification, obligations,
payments, participants, relationships, reputation or follow-up. Keep the GM
dashboard and approval gaps separate from all player panels.

## Historical owner audit at merge #93

scripts.quests.owners resolves every indexed quest plus the
[contract registry](../entities/mechanics/contract-registry.md) and prose
routes through scripts.guild_context.history. At audit this is 58 indexed
quest records and 62 contract references with three identical keys. The 117
lookup keys include aliases and do not count distinct missions. Use the
original owner for details. The 11 active index labels are metadata. Read
dated updates before describing any work as current.

The [checkpoint](../state/checkpoint.json) ends Year 862 Day 117 at 21:00
in Hollow Exchange, Caelthorne. Venom is present. No active Guild expedition
or current wandering contract. Lady Vespara's Day 118 evening appointment
is pending. No new commission accepted. No additional outstanding quest
submission or payable balance is confirmed by that snapshot. Freight Wagon I's
10 GP receivable is a rental. Keep unresolved cases and other balances open.

| Original authority | Verified scope and remaining uncertainty |
| --- | --- |
| [Main quest directory](main-quest-directory.md) | Preserve the original map, open cases, history, evidence, proposals and answer blueprint. The finite ending still has 18 unapproved answers and 14 empty clue routes. No invented answers. |
| [Forgotten Custodian](../entities/quests/forgotten-custodian.md) | Active investigation. Restricted examination and archive comparison remain open. No confirmed identification or new connection to House Ashvale, the original Wardens, Return Custodian Seven or Expedition 47-B. |
| [Gilded Triad](../entities/mechanics/gilded-triad-research.md) | Parallel observations are inconclusive. Preserve separate research, Project Eternal Mind, theoretical Whisperfang II work and unfinished dragon inquiries. |
| [Seven Bells](../entities/quests/seven-bells-investigation.md) and [open quests](../entities/quests/open-quests.md) | Keep actual rescues, individual testimony, conflicting evidence, historical ruins and unresolved identities distinct. Never merge Crown Black Ledger, Crescent Concord, guild incidents or later underground leads by resemblance. |
| [Price of Protection](../entities/quests/inc-wb-862-005-001.md) | Unfunded case. Property held as evidence is separate from earnings. No verdict inferred. |
| [Wayfarers](../entities/factions/wayfarers-guild.md) | G-215 escort 26 GP, G-216 ward repair 32 GP and B-83 missing inspector 40 GP all paid. Only G-215 explicitly marks historical completion. No invented acceptance dates or second deduction. SS-41 revocation has limited scope. |
| [Financial ledger](../state/finance-ledger.json) | WG-853-W01 through WG-853-W11 completed, verified and paid. 4,500 GP gross less 450 GP commission. Original card numbers, individual issuers and some times remain unknown. Preserve Year 848, 852, later 853 and 860 records. |
| [Year 861](../changes/chronicles/year861-days001-078-wandering-bard.md) | Preserve Rhea's party accounting, Duskiel's separate support work, formation of Crossroads, early jobs and assessments. Include [Jammed Southern Sluice](../changes/chronicles/year861-days079-102-wandering-bard.md) WG-LH-861-079-001 alongside the directory. Silverbrook's Stolen Beekeeping Supplies disposition and settlement remain unverified. |
| [Year 862 Day 61](../changes/chronicles/year862-day61-hidden-treasures.md) | Preserve four Caelthorne settlements with original six-person accounting. Missing Caravan and Silent Watermill were later resolved, but their separate payout and incident allocations are unverified. |
| [Days 62–117](../changes/chronicles/year862-days062-117-mind-behind-the-mask.md) | Ashwood retained 8 CP in company funds. Greenhollow paid Veyla and Duskiel 42 GP each. Hollow Iron Mines paid seven permanent and two temporary participants 57 GP each. Tazari and Odran's temporary agreements ended. Broken Spire paid nine participants 43 GP each after 33 GP expenses on 420 GP gross. Company surplus ownership remains separate. |
| [Gilded Shipment](../entities/quests/bg-ct-862-105-001.md) | Independent commission completed, 150 GP paid, 22.6 GP additional currency and 73 GP noncash appraisal. Silent Auction, Black Ledger, Hollow Crown and Traitor's Fortune remain leads. |
| [Running Jackal](../entities/quests/running-jackal.md) and [Shepherd's Fortune](../entities/quests/shepherds-fortune.md) | Tracking remains active. Keep unresolved title, remaining stock and separate official evidence intact. Do not replay gains. |

Preserve unknown, declined, withdrawn, failed and abandoned outcomes at their
actual evidence level. An abandoned location name proves no abandonment of
a contract. Never fill gaps by treating an old notice as accepted or paid.

## Design and balance review

The [28-row register](../state/quests/proposals.json) cites the player's
PR 15 brief, sections 48–50. No earlier matching titles were located in
the audited checkout. All designs remain prospective. Review issuer capacity,
real funding, regional market, actual workload, party size, travel, tools,
materials, injury exposure and professional scope before offering anything.

| Guild design | Proposed rank | Proposed GP | Timing | Review |
| --- | --- | ---: | --- | --- |
| Culvert Scrape | E | 3.5 | 48 h deadline | Compare access and water risk with Reedbeds. |
| Short-Weight Tally | D | 6 | 3 days | The 1 GP refundable surety is specific to this design. Check liquidity and return conditions. |
| Lime-Mortar Survey | D | 7.2 | 4 days | Confirm specialist costs, access and tools. |
| Cold-Linen Escort | C | 12 | 5 days | Route, handling and personnel may consume the margin. |
| Ferry-Rope Witness | C | 14 | 6 days | Establish witness duties and waiting costs. |
| Timber Raft Audit | C | 15 | 6 days | Check cargo claims, river access and crew requirements. |
| Spoiled Reagent Quarantine | B | 24 | 4 days | Review professional authority and material losses. |
| Outer-Road Relay | B | 28 | 7 days | Verify transportation availability and overnight costs. |
| Archive Humidity Check | B | 32 | 5 days | Confirm archive permissions and specialist time. |

| Independent or personal design | Proposed consideration | Duration | Review |
| --- | --- | --- | --- |
| Missing Harness | 9 SP | 24 h | Identify owner and local search costs. |
| Crooked Splint | 1.4 GP plus food | 2 days | Clarify service and meal arrangements. |
| Moved Pasture Stone | 2 GP | 3 days | Confirm boundary authority and evidence. |
| Tallow Stub Run | 1.8 GP | One night | Review access and night work. |
| Burial Debt Clearance | 2.5 GP | 4 days | Confirm release terms and consent. |
| Foundry Flue Watch | 3 GP | Two nights | Review workshop conditions and supervision. |
| Shed-Key Swap | 4 GP | 36 h | Verify authorized property handover. |
| Wagon-Axle Salvage | 30% of supported net proceeds | 5 days | No guaranteed proceeds. Verify title, deductions and sale. |
| Hearsay Check — Iron Vultures | 5 GP | 5 days | Supported refutation may suffice. No presumed guilt. |

Additional concepts have **unknown compensation, rank, duration and location**.
Review Skimmed Caravan Tax for civic jurisdiction, Counterfeit Copper Ring for
meaning and evidence, Rats in Grain Silo for actual ecology, Night-Shift
Bodyguard for agreed coverage and Hazard-Pay Payroll Run for payroll ownership.
Check Sunken Strongbox of Blackwater for site and title, Debt Collector
Ultimatum for lawful alternatives, Hoard of the Bog Drake for folklore and
habitat, Masquerade Vault Heist for fictional scope and Haunted Deposit Vault
for conflicting accounts. Keep criminal themes abstract.

[Settlement wage references](../entities/mechanics/service-price-references.md)
suggest 20 CP per farm day, 50 CP per guard day, 60 CP per skilled smith day,
80 CP per experienced healer day and 100–200 CP per master artisan day.
These are design baselines. The played support agreement paid 8 SP a day
plus provisions. Early F party jobs paid 2.5 and 3 GP. Reedbeds paid 5 GP
plus separate salvage. The D Waterworks Survey paid 32 GP. For comparison,
six guards at the reference rate for five days cost 15 GP before supplies,
exceeding Cold-Linen's 12 GP proposal. A single worker on Missing Harness
could cover a 50 CP guard-day equivalent but still face transport costs.
The B proposals are far below the 420 and 580 GP mixed-party expeditions.
Review the scale of work before assigning a rank. No universal rate follows.

## System boundaries

Use VLCS for capabilities, VNIR for identities, VLCuS for customs and VLRS
for observer-specific trust, reputation and cohesion. Resolve real combat
through VLCoS, including injuries and actual XP sources. VLMS owns magical
examination, professional techniques and research milestones. Check tools,
knowledge, materials, permission and time. VLES owns populations, habitat
and harvest. VLMyS distinguishes claims from facts. VLReS governs religious
requests. VLFS governs institutional authority. VLUS governs identity,
intelligence and legal consequences. Independent actors use VLAS. Apply
regional consequences only to the extent supported by played effects.
Use [exploration owners](dungeon-and-exploration-directory.md) for sites,
observations and returns. Location references and elapsed minutes are inputs
for future travel integration. No routes, sites or discoveries are created.

## Synthetic comparisons

[Regression cases](../tests/test_quests.py) supply disposable objects and
reviewed evidence. None is a current opportunity or a campaign event.

| Case | Result |
| --- | --- |
| Paid independent work | No Guild membership or commission required. On 500 CP agreed pay, a 50 CP refund, 80 CP actual costs, 100 CP advance and 450 CP settlement leave 470 CP. The agreed 400 and 70 CP allocations reconcile. |
| Registered work | A covered 1,000 CP reward leaves 900 CP after commission. A 400 CP eligible student share produces a separate 100 CP post-payment tithe. Repeating the commission fails. |
| Personal favor | Peaceful completion closes an unpaid favor while optional cargo remains untouched. An outstanding return prevents closure. |
| Expertise and choice | A specialist can decline. An authorized E member can participate in prepared B work. High rank alone cannot satisfy an unrelated party requirement. |
| Negotiation | The opening 100 CP offer survives a 140 CP agreement. A negotiated extension changes the due minute from 25 to 40. An estimate alone never expires work. Agreed withdrawal remains possible. |
| Investigation | An observation stays separate from the finding. Evidence-backed refutation succeeds. Missing evidence, repeated objectives and stale decisions fail. |
| Verification | Resolved objectives await required submission and verification. Verified work still awaits money. A paid assignment needs an explicit final closure. |
| Partial work | One of two required objectives supports the agreed 150 CP partial settlement only after separate approval. |
| Competition | A rival accepts a real opening. Another acceptance cannot replace it. Insufficient capacity, premature action and maintenance activity fail. A nonexclusive opportunity survives a competitor's completion. |
| Ownership and progression | Contested property cannot become a reward. Reusing a recovered lot under a second label or issuing the same XP twice fails. Training access grants no mastery. |
| Public and private views | Historical IDs, proposals, other regions and confidential fields stay off the board. Exact grants protect reputation and journal entries from other personas. Changed wording or status needs renewed review. |
| Shared events | A fresh, correctly scoped owner transition verifies. A changed before-image, duplicate business effect or backdated event fails. |
