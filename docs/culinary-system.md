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

The eight prospective designs range from ash-baked tubers to a conceptual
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

## Interfaces for follow-up PRs

| PR | Scope | Foundation contract |
| --- | --- | --- |
| 02 | Education, ten ranks, books, apprenticeships and assessments | Use the ten stable `culinary-rank-N` references and exact-persona recipe knowledge states. Submit verified competence for a required rank or specialized technique, and preserve instruction access separately from book title or practice. |
| 03 | Ingredients, equipment, preservation and inventory processing | Provide original-owner ingredient lots, measured units and condition with separate access evidence. Supply station capabilities and capacity rather than inferring them from category. Route actual processing through inventory. |
| 04 | Preferences, dietary limits, hospitality and meal experience | Supply independently reviewed dietary restrictions and evidence. Use descriptive ordinary meal effects as references and reconcile individual relationships and conditions through their owners. |
| 05 | Final scope requires player review | Leave orchestration and recipe content expansion for the applicable approved pass. |
| 06 | Historical migration, magical meals and interface expansion | Keep historical receipts and certifications separate from definitions. Use existing magic and owner reconciliation to resolve any supported effects. |

After PR 01 lands, PRs 02–04 can use their separate contracts concurrently.
Coordinate shared edits to AGENTS, README, the index, changelog, session bridge,
validators, preservation fixtures and context routing when the branches are reviewed.
