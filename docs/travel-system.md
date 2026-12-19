# Living Travel System

PR 16 builds on #94. It adds planning and verification tools. There is no active
journey ledger here. The [checkpoint](../state/checkpoint.json) still ends Year
862 Day 117 at 21:00 in the Hollow Exchange, Caelthorne. There is no active
Guild expedition. Lady Vespara's Day 118 evening meeting remains pending.

## At the table

1. Check the snapshot and actual party, including the whereabouts of each
   animal, vehicle and custodian. Ask for the destination. Compare known options
   before the player commits. Garrun Flintbeard chooses ordinary company routes,
   assignments, departure times, stops and contract priorities. Duskiel is an
   ordinary E member who can help with stock, animals, performance, observation,
   guardian duties and established combat support.
2. Use the [travel procedure](../entities/rules/travel-procedure.md) and
   [route audit](geography-and-travel.md). Verify permissions, terrain, transport,
   cargo and accessible supplies. State the source, assumptions, range and gaps
   in the estimate. Offer a meaningful choice if delay or cost changes.
3. Establish actual departure. For each meaningful stretch resolve movement,
   encounters, stops and local conditions. Record elapsed time once. Allow
   quiet company and independent decisions. Show date, time and location at
   meaningful transitions, with estimates clearly labeled. Keep normal dialogue
   free of routine administrative prompts.
4. Account for concurrent work, actual consumption, payments and discovered
   information. If blocked, retain the last position. Offer waiting, a verified
   alternative, withdrawal or a supported return. Never assume quest failure.
5. Confirm who and what arrived, where and when. Check animal and vehicle
   condition, expenses, remaining supplies, discoveries, obligations, local
   opportunities and appointments. Leave lodging, purchases and new work to
   actual decisions. Reconcile through the [shared ledger](shared-event-ledger.md).

## Authorities and projections

[References](../state/travel/references.json) are index keys only. The
[field dictionary](../state/travel/schema.json) describes projections for
routes, vehicles, journeys and history. Null means unknown. Its vocabulary
does not certify the existence of any road, season, species or service.
[History](../state/travel/history-audit.json) is read-only evidence with
literal place labels where identity resolution is incomplete.

The entity graph owns settlement identities, containment, route evidence and
classifications. Worldforge V2.1 and Living Atlas 1.0 retain their existing
catalog, visibility, scale, layers, floating regions and gateway restrictions.
An approved alignment does not establish current permission. Use
`scripts.calculate_travel` via `python scripts/calculate_travel.py route --from eastrun --to briarfall-crossing --planning`
for a public planning example. The atlas helper keeps straight-line measurement
apart from routed geometry. Preserve incomplete values, actual traversed
distance, historical estimates and source units independently. Never infer
road length from decorative placement or two unrelated travel times.

The entity registry has 20 routes with unknown mileage. Four forward records
are confirmed. Ashvale Estate to Eastrun took a little over two hours with mode
unknown. Eastrun to Briarfall took about three hours on foot. Blackthorn North
Waystation to Brackenford took about 35 minutes by wagon. Western Mill Lane
took about eight minutes on foot. The other 16 records and all reverse
directions are proposals. Worldforge road geometry is a separate layer. Its
23 V2.1 roads and two gateways do not certify these 20 records for travel.

Use `living_travel.routes` for GM comparison by endpoint and mode. Look at the
original evidence for intermediates, rest points, restrictions, hazards and
jurisdiction. Never export the raw edge. Use `itinerary` to compare explicit stops and reveal missing links. Verify each leg independently.
A return or reroute needs its own supported direction. Only the trusted
adjudicator supplies checked edges, choice, leadership and access approvals to
`step`. An independently accepted bypass needs an existing approved owner.
The helper verifies supplied facts for consistency. It cannot authenticate a
caller or determine actual permission from an approval string.

## Physical time, conditions and commitments

Use the [365-day calendar](campaign-calendar.md) through agency.tick. A
Trip starts Proposed, proceeds through Planning and Ready, then needs a
played departure. A segment receipt records status, source, absolute minute,
position, route, observations and crossed deadlines. Planned ETAs never touch
the clock. Subtract departure from arrival for total minutes. A stopped
journey retains elapsed time. Cancellation after departure requires withdrawal
in place. Actual and intended destinations remain separate.

Use established compatible Worldforge rates when available. Only add exact
movement, loading, rest, crossing and delay components with sources. Retain
days as days when the schedule is unknown. For caravans check the slowest
unit and coordination. Assess slope, surface, bridge width, flood, seasonal
access, daylight, navigation and watch requirements. Local weather can close
a ford or require shelter. Require evidence for conditions and consequences.
No external weather feed, universal multiplier, automatic damage or annual
season boundaries. Use regional VLES evidence for migration and habitat.

The [weather adapter](persistent-weather.md) supplies one set of environmental
inputs for a verified region, including visibility, road surface and animal
care context. Apply applicable weather effects once through the normal travel
resolution. Verify shelters, water access, animal tolerances and route
obstructions with their own sources.

Keep deadlines in the original VLQS terms. A crossed deadline prompts review,
including valid extensions and employer expectations. An evening appointment
has no invented exact minute. Regional access follows VLFS jurisdiction,
VLGS agreements, VLReS protected sites, VLCuS customs and VLUS evidence.
Check border rules, actual tolls and private permission individually.

VLAS commitments check simultaneous actor use and resource reservations.
Use VLCS and VNIR for capabilities and exact identities, VLRS for trust,
privacy and consent. Allow reading, animal care, music, maintenance, cooking,
practice, silence or refusal. Record actual outcomes through VLAS. Existing
Legion orders require available members, range, resources, permission and
outcome evidence. They cannot automatically clear dangers or advance company
work. Separate subjective time from physical intervals. [Thought Acceleration](../entities/mechanics/sovereign-thought-acceleration.md)
uses 6× cognition, 40 personal MP and ten minutes of recovery. Verify the
original duration window before use. The projection requires that external
review and does not establish an unrestricted duration. Eternal Mind grants
no higher multiplier, physical work, research completion or automatic recharge.

## Transport and stock audit

| Authority | Finding |
|---|---|
| [Barrow](../entities/creatures/barrow.md) | One personal horse, healthy equipment carrier at adoption. Check Theron's roughly 400 lb plus gear against verified suitability. No new limit or cart assignment. |
| [Bruno](../entities/creatures/bruno-thornroot.md) | Thornroot household's trained ox. Age four, about 1,480 lb, HP 48, DEF 12. Body weight cannot establish draft capacity. |
| [Day 117](../changes/chronicles/year862-days062-117-mind-behind-the-mask.md) | Flint and Bramble belong with the company wagon. Barrow, Cinder, Onyx, Mist, recovered light bay mare and bay riding gelding remain separately listed. Preserve unresolved title and veterinary questions. Cinnamon and Lavender went to Elira. Never merge older numbered or named horse references by inference. |
| [Crossroads](../entities/items/crossroads-expedition-wagon.md) | Joint 136 GP package, 1,500 kg payload. Upgrade proposal unpaid. |
| [Fleet and rentals](../changes/chronicles/year862-days062-117-mind-behind-the-mask.md) | Freight Wagon I 1,350 kg, Marwen 14 days, 4 GP received and 10 GP due Day 118. Freight Wagon II 1,350 kg returned Day 111 with 6 GP final paid. Freight Cart II 550 kg final 3 GP received Day 117. Renters supplied teams, drivers and operating costs. Older damaged cart equivalence unresolved. |
| [Covered Wagon II](../entities/items/salvage-covered-wagon-ii.md) | Restored 950 kg mobile workshop. Salvage Cart I separately rates 450 kg. |
| [Sovereign Expedition](../entities/items/sovereign-expedition-wagon.md) | 60 MP maximum. Historical full charge gives no current charge or location. Keep original storage, certification and fittings with this owner. Vanguard and Ashvale Lodge supply wagon have separate 120 and 80 MP maxima. |
| [Utility design](../entities/items/modular-utility-wagon-system.md) | Duskiel and Fenn each own half the design. Copperwheel's nonexclusive 90-day manufacturer-funded five-unit pilot followed sample approval. Combined royalty 15% gross. Two sold at 1,300 CP each, 195 CP paid to each designer, three remain. No automatic unit ownership. |

Use the actual VLILS manifest and custody receipts. Project each load once
in grams, litres and occupied seats including passengers, equipment and
nested cargo. Independently verify volume, dimensions, mass and seating.
For a drawn wagon add tare before comparing evidenced individual allocations
with team capacity. Check harness, surface and animal condition independently.
No default shares, repairs, feature transfers or durability losses. Check
wheel, axle, frame, harness and magical components when warranted. Record
real materials, time, costs and maintenance through their owners.

Use actual food, water, feed, fuel, shelter, tools and medicine by owner.
Check species needs, exertion, party size, available stock and elapsed time.
VLES governs permission, knowledge, habitat, time and actual yields from
foraging, fishing and hunting. Use local stock, price and completed exchange
for replenishment. VLEcS owns CP, receipts, tolls, professional services,
rentals, reimbursements and agreed cost shares. Never blend reserves, company
and personal purses. The account helper previews signed owner deltas and
returns spent transaction keys for the next check. A preview authorizes no
purchase. Use VLILS stage and the finance ledger for real changes.

Verify inn ownership, services, vacancy, permissions and quote before booking.
At camp check shelter, equipment, animal care, cooking, watches and departure
preparation. Distinguish sleep, rest, treatment, repair and magic. VLCoS and
VLMS resolve actual healing, injury, mortality and MP. No full reset or
automatic mastery. Duskiel may perform learned music voluntarily. Last Encore
remains Duskiel-only at 97/100. No automatic earnings.

## Magic and persona limits

Check VLMS knowledge, range, destination, capacity, environment, equipment,
access, current tariff and the named pool before use. Spatial Step is listed
at 9 MP and voluntarily unused for ordinary wandering. VLMS quotes
Extended Spatial Transfer at 21 personal MP. Verify scope and destination.
[Independent flight](../entities/mechanics/independent-magical-flight.md)
requires suitable atmosphere and active control. Its ordinary and advanced
sustained speeds are 120 and 240 mph. The tested 360 mph burst lasts at most
ten seconds and costs 35 additional MP. Use the registry's activation and
per-minute tariffs. Levitation costs 20 plus 2 per minute, Wind Flight 25
plus 4 per minute and Sky Sovereign Flight 45 plus 9 per minute.
Duskiel needs explicit exceptional authorization for magical shortcuts.
Venom has no routine direct casting, flight, transformations, Spatial Step,
Last Encore or unapproved Legion intervention. Retain permitted passive
effects. Ward Sense costs 5 MP within its learned scope. It grants no
continuous detection, intent reading, automatic danger warning or resolution.

[Residential Shadow Realm Anchor I](../entities/items/duskiel-research-collection.md)
tested 200 lb of nonliving cargo, prepared receiving compartment, 120 MP,
60 seconds and stability 3/5. Keep later preliminary work separate. No
passenger transfer or universal anchor network. Validate Bag of Holding and
each Vault version separately. [Vault V](../entities/items/sovereign-infinite-vault-i.md)
records 40,000 MP at close, 1,000,000 cubic feet or 5,000 tons. Actual
occupancy remains unknown. Check both bounds, retrieval rights, preservation
and independent pools. No living storage.

The [Ark](../entities/items/sovereign-celestial-ark.md) was completed Day 348,
with Cassian commanding and permanent crew. Certified routes, atmosphere,
gravity and emergency return remain scoped. Dimensions, independent power
specifications and named roster remain incomplete. Verify actual access.
Worldroot living transit was tested on a specific route only.

## Encounters

The [Year 861 rule](../entities/rules/road-encounter-system.md) takes precedence
over the player brief's [comparison](../state/travel/encounter-review.json).
Preserve the seven [intensities](../entities/rules/darker-world-simulation.md)
in VLAS order, 3, 4, 3, 5, 3, 3 and 4 out of five. Independence does not
raise combat frequency. Crime does not imply universal guilt.

Use one check per meaningful road segment during authorized play. Bind a
stable segment, regional evidence and private session log before calling
the die. Protected city roads +4, regular trade patrols +2, countryside 0,
unpatrolled woodland −2, known criminal territory −4, lawless or contested
territory −6. Clamp to 1–20. Preserve raw and adjusted roll. Never reroll
to force activity. The Python log is caller-owned. Persist it privately
between calls and sessions. No new frequency for short movements.

| Approved adjusted roll | Possibility |
|---|---|
| 1–2 | Severe hostility |
| 3–5 | Bandits, hostile adventurers or criminal evidence |
| 6–8 | Dangerous creatures |
| 9–11 | Suspicion or environmental hazard |
| 12–14 | Merchants, refugees or ordinary travelers |
| 15–17 | Uneventful |
| 18–19 | Beneficial discovery |
| 20 | Rare opportunity or unusual meeting |

The alternate raw d20 counts are 5 quiet, 3 social, 2 commercial, 2 wildlife
or discovery, 2 environmental, 2 assistance, 1 suspicious, 2 hostile and 1
exceptional. These total 100%. In particular its 20 would mean exceptional
danger, conflicting with the approved high result. It has no live trigger.

Check recent events, weather, terrain, visibility, patrols, faction activity,
available actors and geographical eligibility before presenting a possibility.
Allow quiet observation, conversations, trade refusal, environmental delay,
aid without reward, avoidance or withdrawal. VLES owns wildlife and real
populations. VLMyS separates rumor from discovery. Suspicion proves no crime.
VLCoS handles actual conflict with finite opponents and fair warning. Even
exceptional danger requires specific mechanical and local evidence. Preserve
the category if eligibility remains unresolved. No automatic combat, loot,
payment, injury, reputation change, map pin or quest.

## History and outstanding evidence

See the [ten source-linked records](../state/travel/history-audit.json).
The Year 848 update records Vanguard travel to Greyhaven's horse market.
Year 859 Days 69–73 include independent flight beside dragons. Year 860
Day 47 records Worldroot entry and Day 60 the Equilibrium Sanctuary. The
celestial register identifies discoveries without certifying Ark use per leg.

Year 861 proceeds from Ashvale through Willowbrook, Briarford, Alderwick,
Reedmere, Hawthorn, Bramblehaven, Hollowfang, Bramblehaven, Rivergate,
Sunken Bell Tower, Rivergate, Forgotten Tollhouse, Lockhaven and Silverbrook.
Days 16–24 include Lake Aldermere, Watcher's Isle and Lantern's Refuge.
Days 36–47 cover Bramblehaven and Whispering Woods. The escort reached
Silverbrook Day 95 at 15:30. The Day 102 woodland result was 6 − 2 = 4.
Underhill has no verified match in the searched records. Leave it unresolved.

Year 862 Day 12 departure decision preceded the played seven-day trip to
Caelthorne, arriving Day 19 at 11:20. The later Greenhollow return with
Veyla is distinct from the company's return toward Caelthorne. Do not infer
a missing timestamp, expense, distance or continuous surveyed corridor.
Never replay a historical outcome.

## Context and reconciliation

Run `python scripts/campaign_context.py venom --topic travel --travel-section time --travel-subject current`.
Time and location are limited to the active checkpoint persona. For other
sections a trusted caller supplies exact discovered, reviewed Disclosure
objects and observer grants. Source hashes invalidate stale wording. The
render helper escapes content and emits independent closed details. Keep
private data outside this checkout. These are reusable components for the
campaign interface. There is no new live dashboard or atlas layer.

During authorized play use one stable basis per departure, interval, encounter
or arrival, and original transaction identities for economic effects. Use
related shared events for the separate owners. Validate the private ledger,
before and after hashes, visibility, time and effect uniqueness. Calendar
advancement requires its dedicated reconciled event. Use the existing
mechanic-specific checks for rewards, stock, mortality, materials, relationships
and independent operations. Never replay an effect under a fresh label.

## Synthetic comparisons

| Examples | Expected result in the fixtures |
|---|---|
| Pedestrian, historical unknown distance | Compatible foot estimate retained. No inferred mileage or wagon speed. |
| Horseback, drawn wagon, freight | Verified sample load fits. Unknown mount capacity, excess volume and insufficient team fail independently. |
| Mountain, forest, river crossing | Sourced snow retained. Forest compatibility checked. Unknown crossing time leaves ETA open. |
| Peaceful wildlife, quiet road, merchant | Observation and conversation remain choices. Quiet receipt survives retry. No mutation. |
| Environmental delay, deadline | Delay crosses a commitment once and leaves the quest decision open. |
| Camp, company, concurrent work | Rest uses actual minutes. Garrun leads. A passenger can read within the same interval. Conflicting reservations fail. |
| Magic with and without access | Authorized sample subtracts the verified tariff. Wrong persona, missing access or excessive cargo fails. |
| Interruption, withdrawal, arrival | Stop retains the ford. Withdrawal preserves elapsed time. Confirmed arrival records one destination and duration. |
