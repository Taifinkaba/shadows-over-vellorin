# Vellorin Living Culinary System

Cooking supports everyday meals, recreation, hospitality, cultural traditions,
professional service and future magical research. The
[Living Culinary System rules](../entities/rules/living-culinary-system.md) own
recipe definitions, technique and meal classifications, preparation requirements,
read-only plans, check receipts and scoped retrieval.

## Existing authorities

| Question | Authority |
| --- | --- |
| Can this persona use the workspace, hire help or assign company staff? | [Agency](npc-agency.md), the workspace or employer owner, and actual consent. Garrun directs Crossroads. Legion assistance requires explicit authorization and available personnel. |
| Is a material available, edible or owned? | [Ecology](ecology-system.md), botanical records and [inventory](inventory-system.md). Verify presence, lawful harvest, yield, condition, custody, accessible quantity and permission separately. True Dragons and other sapient individuals retain their agency. |
| Has there been a purchase or paid service? | [Economy](economy-system.md). Actual amounts use integer CP. 10 CP equal 1 SP and 100 CP equal 1 GP. Estimates, price history and menus do not make postings. |
| When can work occur? | [Calendar](campaign-calendar.md), [seasonal life](seasonal-life.md), seasonal scheduling, and actual location, travel and environmental evidence. Concurrent work shares a physical timeline. |
| What can the cook do? | Existing demonstrated training and reviewed permission. [Magical progression](magic-progression.md), [education](magic-education.md) and [engineering](magic-engineering.md) own learning, runic equipment, certification and magical costs. |
| What did a meal change? | Existing condition, recovery, progression and [relationship](relationship-system-guide.md) owners. Use documented effects and individual evidence. |

## Classifications and techniques

[Classifications](../state/culinary/classifications.json) keep dining class,
ingredient rarity, dish quality, and culinary properties independent. Dining
class ranges from Poor to Royal and describes service and presentation. Rarity
ranges from Common to Mythical and never supplies availability or efficacy.
Quality ranges from Ruined to Masterpiece and describes a resolved preparation.
Properties can coexist. Medicinal, alchemical, enchanted and experimental
labels confer no effect. Ordinary meal effect references describe nourishment,
hunger satisfaction, warmth, comfort, enjoyment, hospitality and ordinary
recovery support. Any actual change requires its own owner and supporting rule.

Recipes may use several categories such as bread and trail ration. The categories
carry no universal meal schedule. The technique registry covers fire, liquid,
pan and slow cooking, baking, preservation, butchery and preparation, beverages,
gourmet work and magical research. Smoking has a single ID in two disciplines.
Magic techniques are research-only. Technique IDs establish no competence.

## Version 1 recipe registry

The [JSON Schema](../state/culinary/schema.json) covers three versioned registries.
The [recipe registry](../state/culinary/recipes.json) holds stable IDs and aliases,
record and provenance status, source paths, origin and regional references,
classifications, technique and equipment requirements, specialized prerequisites,
rank and difficulty references, durations, capacity, yield, utilities, environmental, dietary
and storage considerations, preservation evidence, quality possibilities,
ordinary effects, certification references and discovery boundaries.

A JSON `null` means unknown. An empty list means the owner explicitly supplied
no entries for that field. For an ingredient slot, `"any"` is an explicit
preparation state or condition with no restriction. For rank, `"none"` is an
explicit absence of a threshold. For batch capacity, `"unlimited"` records the
absence of a recipe-specific cap. It supplies no equipment, stock or time.

The foundation's eight prospective designs range from ash-baked tubers to a conceptual
Emberpear dessert. The Emberpear owner establishes a luxury ingredient and some
historic service, not the dessert's formula. Quantities, origin, author, prices,
preparation times and other unsupported details remain unknown. Synthetic recipes
live only in disposable tests. A definition grants no cookbook, recipe knowledge,
stock, equipment or finished dish.

### Ingredients, equipment and capacity

Each ingredient, fuel or water slot records an exact quantity, unit kind and ID,
material owner, preparation state, condition and culinary function when known.
Optional ingredients are reported separately and do not block eligibility.
A quantity is an integer, decimal string or rational string. Count, mass, volume
and authored portions remain separate. The planner matches the exact unit and
does not convert between measurements. If an original owner authorizes and
documents a conversion, pass the reviewed amount already expressed in the
recipe unit and preserve the original receipt.

A substitution must be listed for that slot's culinary function and have
reviewed slot clearance, any required properties, recipe-specific restrictions
and dietary clearance. Provide quantity and access evidence separately. The
planner never carries over magical properties automatically. Several lots may
cover an ingredient, and each lot's quantity is counted once across all required
slots. Unknown lots or quantities do not satisfy a requirement.

Camp equipment, Adventurer's kitchen, Mobile kitchen, Professional kitchen and
Runic kitchen are equipment categories. A station independently reports working
capabilities, access and capacity in servings. A tier supplies none of these
facts. Runic temperature control and isolation require the engineering and magic
owners. Verify legal access, staffing, functioning tools and the workspace before
using the station.

## Read-only preparation planner

Load the catalog and call `plan_preparation(catalog, recipe_id, preparation)`
with the actor, active persona, location, servings and reviewed
`Preparation` inputs. Supply `Evidence` for owner and role authorization,
workspace access, environmental suitability, specialized prerequisites and exact
rank or technique competence. Use `IngredientLot` for actual accessible stock and
`Station` for equipment capabilities. A reviewed interval supplies exact minutes
and its source. An absent or unverified input stays unresolved. The caller
reviews source truth, including ownership, condition, forecast versus observation,
capacity and actual consent. Supply per-ID findings for declared environmental
restrictions and other prerequisites.

The result identifies eligibility, verified gaps, unverified access or quantity,
required capabilities, competence, environment, source references and capacity.
Timings are estimates on the supplied interval. The planner multiplies exact
quantities by the planned batch scale and keeps source units. Six base servings
and eighteen requested servings require three full batches under a scaling
recipe. Partial batches require explicit permission and a known minimum.
Where partial batches are prohibited or below that minimum, a scaling recipe
may use another full batch and report the planned surplus. Durations remain
per wave, including any resting or processing time. Overlap requires reviewed
parallel staffing, distinct station resources and capacities, and authorization.
A shared worker or tool cannot run two simultaneous stations. Actual yield,
waste, losses and rest still require evidence.

## Cooking checks and reconciliation

`resolve_cooking` stages a private, read-only receipt with actor, persona, recipe,
technique, check ID, governing rule, supplied difficulty, sourced modifiers,
actual roll and result when applicable. Use the existing `resolve_check` and
a verified rule. Replay protection uses earlier stable IDs from the caller's
session record. Routine work requires independently proven competence and a
verified rule permitting adjudication without a roll. Interrupted or blocked
work can record its status without a roll. Controlled experimentation still needs
verified prerequisites and authority. A supported quality mapping is separate
from success, failure and actual output.

Numerical candidates for a later review include per-technique DC ranges,
professional modifiers and time changes for scaled batches. No numerical cooking
defaults or critical rules are active. Failure does not impose illness. An
interruption or failure does not establish ingredient consumption, waste,
contamination, salvage or actual servings. Before a retry, check the original
attempt and remaining accessible inputs with the inventory owner.

During an authorized session, stage verified effects under stable operation,
check and claim IDs with the existing [shared-event](shared-event-ledger.md)
workflow. The receipt can carry the existing operation and claim IDs from the
authorized caller. Preserve chronology, authorization, evidence, owner fingerprints and
idempotency. Apply any verified resource, stock, financial, relationship,
progression or calendar effect through its original owner at reconciliation.
The planner and resolver write no ledger and create no gameplay action.

## GPT context and visibility

```bash
python scripts/campaign_context.py duskiel --topic culinary
python scripts/campaign_context.py duskiel --topic culinary --culinary-section techniques --culinary-subject preservation
python scripts/campaign_context.py duskiel --topic culinary --culinary-section equipment
python scripts/campaign_context.py duskiel --topic culinary --culinary-section recipes --culinary-subject rustic-hearth-bread --gm
python scripts/campaign_context.py duskiel --topic culinary --culinary-section references --culinary-subject session-v-cookware --gm
```

Use exact IDs for recipes and for ingredient, equipment and eligibility queries
about a particular recipe. Normal context returns public knowledge and only
claim-level disclosures reviewed for the exact persona. A known title has
its own view. Practical knowledge and access to instructions are independent
evidence. An unknown or restricted reference has the same response. Eligibility
without reviewed inputs stays unresolved. An authorized local GM can supply
`Preparation` and reviewed discovery evidence to the Python query. Only the
trusted context may return plan detail and owner receipts. Public-facing code
must pass only player-reviewable evidence to a player eligibility query. Starter
designs and the historical audit use the local GM projection. Keep unrevealed
recipes, private inventory, identity links and discovery receipts outside the
public repository. Session startup and handoffs keep their current size.

## Historical references

The [audit registry](../state/culinary/references.json) links estate, farm,
botanical, inn, tavern, business, transport and festival owners alongside the
Session IV register and Session V closing sources. The Wayfarer's Cottage kitchen
is an unbuilt blueprint. Session IV describes planned cooks, bakers and beverage
servers, Day 359 delivery and Days 361–365 festival targets. Supplier replies and
deliveries stay unverified. Pot and utensils in Session V remain reported
belongings pending custody and title review. This audit creates no historical
recipe, new inventory, staffing decision, operating kitchen or sale.

## Education and profession

The [education catalog](../state/culinary/education.json) defines ten culinary ranks and seven
technique stages. The [book catalog](../state/culinary/books.json) describes five approved
foundational volumes and fifteen specialty titles. Curriculum describes a proposed path to
learning. Copies, authors, editions, stock, prices and access require original evidence. A
`ReadingGrant` belongs to a particular physical copy, actor and persona. Use the existing
reading and license review for scope, permission, language, authenticity and expiry.

`LearningEvidence` refers to a completed interval, outcome, technique, recipe, access and
any required equipment or instruction. `review_learning` reports theory and practice
separately. Record failed attempts, exact demonstrated quality and actual feedback.
`review_rank` evaluates a distinct authorized assessment against a proposed rank. Unknown
rank remains unknown until the appropriate owner records an assessment. An explicitly
approved point threshold can supplement, but does not replace, assessment evidence. The
registry contains no active point thresholds. `recipe_familiarity` keeps instruction access,
theory, practice and mastery independent. Signature dishes require reviewed mastery, repeated
demonstration and a separately evidenced designation. General rank supplies no technique
mastery, teaching authority, license, character XP or magical certification.

## Ingredients, harvesting and equipment

[Ingredient definitions](../state/culinary/ingredients.json) cover twenty-one categories.
Resolve current title, custody, lot quantity, exact unit, condition, edible use and
verified restrictions independently. `ingredient_lot` projects an original inventory
item into the preparation planner. It can report an unknown quantity or access finding
while keeping material identity and measured units. Verified contaminated and spoiled
inputs are unsuitable even if a recipe accepts any preparation state. A substitution
requires the recipe's compatibility checks and each diner's own restriction review.

`review_sourcing` checks permission, identified specimen, condition, tools, competence,
yield, processing and storage. Actual harvested wildlife material uses the existing ecology
receipt and its remaining-yield check. Cultivation and gathered botanicals retain their
agriculture, ecology and inventory owners. Merchant sourcing requires the separately
documented payment and title. True Dragons and sapient people are outside ordinary harvest
routes. Defeat, death, rarity or a record of possession establish no edible yield.

The [equipment catalog](../state/culinary/equipment.json) defines capabilities across five
tiers. Named designs do not supply a station or an operating capacity. At a real kitchen,
review each station's working capabilities, access, staffing limit, serving capacity,
dependencies, storage and restrictions. Set a verified affirmative finding for a utility
that is either satisfied or explicitly unnecessary for that station. The reservation
review rejects duplicate identifiers and withholds stations when overlapping workers,
tools, resources or the station itself conflict. Planned and under-construction kitchens
stay outside ordinary preparation. Runic facilities need an independently verified
engineering authorization for their documented capability and separate pool.

## Preservation, actual servings and consumption

[Preservation methods](../state/culinary/preservation.json) include ordinary processing,
storage approaches and a certified magic route. A `Processing` review stages exact
elapsed work, condition, storage and consumable evidence through inventory. The recorded
input quantity must equal output plus loss in the source unit. Keep custody and owner
unchanged by processing. Source-backed usable periods require independent evidence.

`review_storage` reuses the seasonal preservation review and consults a supplied
material-specific `StorageRule` for elapsed time, temperature, moisture, container
condition, processing state and initial condition. Unknown rates return unresolved.
A projection only sets a review date. No automatic loss is written during play or
maintenance. An actual spoilage finding goes through inventory.

A `Batch` describes a produced meal alongside its original inventory item and production
receipt. Supply a reviewed roll or routine outcome, exact elapsed time, actual quality,
verified consumed lots, output and provenance when using `stage_cooked_batch`. Review
inventory and quality for an interrupted, failed or partial attempt before recording
its particular changes. `batch_view` reads the remaining servings from inventory.
`stage_consumption` requires individual choice, dietary compatibility and either a
reviewed usable period or a separate current inspection. Its receipt binds the diner,
the consumed portion and the original inventory transaction for experience review.

## Individual preferences and dining experiences

A character owner may provide an optional `Profile` containing scoped `Preference` claims.
Keep personal statements, observed choices, repeated preferences, verified restrictions,
third-party reports and assumptions distinct. One choice is an observation. Review the
individual and the actual context. Culture and species describe no automatic preferences.

`menu_compatibility` evaluates verified dietary coverage, reviewed alternatives and
ingredient tags. Missing knowledge yields an unresolved review. The result carries
neither consent nor enjoyment. Each `meal_experience` uses an individual consumption
receipt and sourced observations about freshness, quality, surroundings, company,
presentation, service, memory or other relevant factors. Diners can respond differently
to the same dish. Nourishment, warmth, comfort and ordinary recovery are referrals to
their existing owners. Descriptors carry no HP, MP, XP, attribute or combat changes.

The ordinary shared meal adapter accepts a separately authorized VLRS
`shared-activity` event with a reviewed direction and contextual base value in the
existing 0–2 range. Use `meal-{consumption-event-id}-{direction-ref}` as its stable claim ID. The original relationship owner applies repetition, modifiers,
bounds and replay checks. Keep attraction, romance, agreements and formal relationship
statuses with their independently evidenced owners. Use stable event, claim and
transaction identities when submitting an isolated owner batch via `review_owner_changes`.

## Applied context and data dictionary

Use `--topic culinary --culinary-section SECTION --culinary-subject ID`. The
`education` and `preservation` sections provide concise rules. Trusted local
`--gm` can inspect `books`, `ingredient-catalog`, `equipment-catalog` and
`practice-references`. The Python interface accepts exact-persona reviewed
`Disclosure` records for `rank`, `competence`, `familiarity`, `available-books`,
`accessible-ingredients`, `stations`, `preservation-reviews` and `meal-experiences`.
`preferences` takes an original-owner profile and individual disclosure evidence.
A query without an applicable disclosure returns unknown. Keep sensitive health,
identity and personal preferences outside public context. Ordinary session startup
and shutdown use their existing paths.

| Reference | Meaning |
| --- | --- |
| [Applied schema](../state/culinary/practice.schema.json) | Version 1 definitions, bibliographic evidence, ingredient and equipment classifications, preservation methods and historical references. |
| `LearningEvidence`, `ReadingGrant` | Original actor, persona, source, mode and elapsed interval. Owner reviews supply the outcome. |
| `Kitchen`, `KitchenStation`, `Reservation` | One operational state, individual capacities and authorized intervals with named staff and resources. |
| `Processing`, `Storage`, `StorageRule` | Actual work versus a read-only storage projection. Data includes source unit, output, loss, utility clearance and any applicable elapsed rate. |
| `Batch`, `MealConsumptionReceipt` | Played output provenance and exact diner portions tied to the original inventory receipts. |
| `Profile`, `Preference`, `Disclosure` | Original character owner, evidence type and explicit persona scope. An empty review discloses no character record. |

The [applied historical audit](../state/culinary/practice-references.json) routes
existing books, botanical and provision records, estate facilities, wagons, suppliers,
festival plans and a documented dinner. It establishes no retrospective mastery,
dietary trait, physical kitchen, available ingredient lot or confirmed delivery.
Garrun retains Crossroads command, and any Shadow Legion participation still
requires the existing authorization and agency procedures.

## Commerce, workforce and catering

[Release definitions](../state/culinary/release.json) describe business categories,
employment arrangements, professional roles, and competition designs. Use a
`Business` to reference the existing business owner and independently verified
facilities, menus, operating state, staff, schedules, permits and obligations.
A versioned `Menu` lists dishes and service options. `review_menu` needs the
merchant's actual opening, available portions, buyer scope and applicable quote.
Historic prices, forecasts, offers, agreements and completed payments remain
distinct. `stage_food_trade` joins a supported quote to the existing inventory
title transfer and the original buyer and seller accounts. Related receipts share
the same event and transaction IDs. Partial service and additional lots require
separately supported portions or an aggregate receipt reviewed by their owners.

For scenarios, `forecast` calculates production cost, exact per-serving cost,
unsold portions, waste, gross revenue, operating expenses and break-even
feasibility in copper. Use explicit zero for a cost known to be absent and null
for a cost still open. Use `realized_report` only on completed original account
receipts. Supplier stages distinguish negotiations and agreement from dispatch,
partial delivery and completion. Review invoices and payments independently.

Employment reviews require the applicable owner, consent, terms, qualifications,
schedule and exact compensation where owed. `review_shifts` checks people,
capacity, rest, prior commitments and shared tools. Professional evidence and
notifications route through their original owners. Garrun directs Crossroads,
and Legion work requires explicit supported authorization. NPC opportunity
reviews use VLAS and applicable time, knowledge, resources and consent.
`expedition_meal_review` connects the existing seasonal cooking opportunity to
documented camp, wagon or settlement access and the travel party's schedule.

`plan_catering` takes separate service windows, recipe plans, verified staff,
exclusive dependencies, original inventory quantities, supplier receipts and a
cost scenario. It aggregates exact lot requirements and detects overlaps. Review
water, fuel, storage, maintenance, packaging, stalls and other site assumptions
through explicit resource evidence. Production is projected, and an event still
needs authorization. Vendors retain their own goods and receipts. Contest
criteria and outcomes require the relevant organizer and judges, with no
automatic prizes or rank adjustments.

The festival view reads the original Session IV register and calendar
occurrence. Year 862 Day 359 remains the delivery target and Days 361–365 the
planned festival. Staffing and spending figures remain proposals. GM access
is scoped to the chosen persona's own investment proposal. A separate
investment-share calculation needs completed original receipts. Vendor
settlement, fees and refunds use original owner evidence.

## Regional cuisine and historical references

The regional collection contains 14 contextual study categories and a curated
set of prospective dishes. [Traditions](../state/culinary/regional-cuisine.json)
route applicable geography and culture records. They do not assign habits to
a population or tastes to a person. Recipe origins, actual seasonal
availability, ingredients, quantities and prices remain unknown unless sourced.
`recipe_acquisition` requires persona access and a specific played receipt.
Reverse engineering needs actual study and a documented trial. Familiarity and
practical mastery remain independent.

The [historical projection](../state/culinary/historical-references.json) pins
excerpts and owner paths for historical meals, ingredient and equipment
purchases, earlier stock, distinct inns and other facilities, and unresolved
catering or custody questions. Use the original source for quantities and
timing. There is no ledger replay. Exact serving evidence, missing session
receipts, private preferences, purchases, author attribution and culinary
qualifications remain open where unsupported.

## Magical preparation, research and recipient review

The effect and research lists define scope for review. The shipped catalogs
contain no active culinary certification or numerical balance default. Use the
original magic education, specialist competence, engineering, equipment and
inventory owners. Experimental observations and failures can be reviewed
through the existing engineering workflow. Training, trials, stability,
certification, approved production and monitoring remain distinct.

An independently verified `Certificate` binds one recipe, written rule,
identified edible material, measured batch quantity, technique, actual
equipment and pool kind. Verify the practitioner, lot, equipment condition and
access. `review_infusion` previews a bounded withdrawal from a particular pool.
`plan_preparation` and `resolve_cooking` accept that review for the exact
authorized magical preparation. Record actual cooked output with the original
inventory owner. `confirm_infused_output` requires its production receipt and
the separately verified finite mana receipt. It verifies consumption of the
certified input. A concept or an ordinary cooking check supplies neither
receipt.

`resolve_effect` requires a matching individual serving receipt and verifies
recipient scope, contraindications, activation, expiration and stacking. Its
stable claim attaches to that consumption and certification. Restoration is
bounded by the actual original resource maximum. HP, MP or condition outcomes
remain original-owner proposals until separately reconciled. No automatic
healing, ongoing recovery or effects occur during maintenance. Lawful,
identified, non-sapient monster material still needs original edibility and
research evidence. True Dragons and spirits remain outside ordinary culinary
harvesting. Fictional contamination or suspected illness requires separate
observations and owner referral.

## Campaign workspace and session flow

The trusted local campaign dashboard has an optional **Culinary** disclosure.
Its twelve independent panels load only when opened. Exact recipe lookup shows
a concise card with classification, technique and ingredient requirements,
equipment, timings, servings, knowledge and eligibility. Proposed dishes stay
proposed. Verified live recipe or pantry details need a reviewed persona
disclosure. Action buttons draft an editable proposal and never dispatch a
gameplay request. The text alternative is the existing culinary CLI topic.

Examples include `--culinary-section professions`, `--culinary-section
recipe-catalog --culinary-subject grilled-river-trout --gm`,
`--culinary-section festival-planning`, `--culinary-section culinary-profile
--culinary-subject ID` and `--culinary-section historical-references --gm`.
Use `Disclosure` with reviewed sources for known recipes, private equipment
and actual preparations. Keep the default scene and handoff small.
`startup(..., culinary_query=...)` is opt-in for trusted local use.
`review_close(..., culinary_claims=..., culinary_events=...)` accepts only
already played events by the exact final instant. It checks claims against
the isolated original-owner batch when provided. No closure work is played.

## Culinary release sequence

1. PR #111 established the culinary foundation and recipe registry.
2. PR #112 added education, ingredients, equipment, preservation and meal experiences.
3. PR #113 adds commerce, workforce, regional cuisine, festival catering, magical preparation, historical references and final integration.

Review remaining difficulty, study, mastery, pricing, wage, throughput,
spoilage, mana and effect values individually. Unmerged or absent play remains
pending with the original evidence queues.
