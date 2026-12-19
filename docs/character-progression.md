# Living character progression

[VLCS](../entities/mechanics/living-character-system.md) owns current values. Use the structured sheet for a person's last recorded resources, equipment and skill ratings. Earlier prose and historical snapshots can differ. Preserve unknowns and keep rank, profession, qualification and personal capability separate.

## Crossroads review

The [eight assessments](../state/progression/assessments.json) cite historical intervals, individual actions and the pre-review main commit. Each interval bounds the evidence. It supplies no award date. The proposed values below use the original attributes for every transition. They assume default growth pending override review.

| Member | Rank | Level | Max HP | Max MP | DEF natural / equipped | Proposed STR DEX CON INT WIS CHA |
| --- | --- | --- | --- | --- | --- | --- |
| Garrun | C | 2 → 5 | 54 → 78 | 35 → 56 | 17 / 26 | 19 10 19 12 14 12 |
| Veyla | C | 2 → 5 | 42 → 66 | 30 → 48 | 15 / 25 | 18 12 18 10 13 13 |
| Fenn | D | 1 → 4 | 22 → 37 | 25 → 49 | 8 / 13 | 7 19 11 17 13 12 |
| Iselle | D | 2 → 5 | 29 → 44 | 80 → 113 | 9 / 15 | 7 12 11 21 17 14 |
| Elira | D | 2 → 5 | 37 → 58 | 85 → 118 | 10 / 16 | 12 10 16 16 21 14 |
| Rhovan | C | 3 → 5 | 48 → 62 | 38 → 56 | unknown / 19 | 14 21 16 12 18 10 |
| Morga | C | 3 → 5 | 68 → 88 | 32 → 44 | unknown / 31 | 21 9 22 10 13 12 |
| Sylvara | C | 2 → 4 | 31 → 41 | 120 → 146 | unknown / 15 | 8 12 11 23 17 14 |

Current HP and MP stay as recorded, including three unknown pairs. Garrun and Elira already have Dungeon Exploration 4/5 and 2/5 respectively. Fenn's Mechanisms and Iselle's Mana Efficiency already stand at 3/5. Count none again. All skill targets and 24 technique concepts await independent assessment. A name search of the entity and state registries found no exact technique collision. “Flow Control” also occurs inside descriptions of airflow control. Recheck aliases and definitions before registration. Null prerequisites, costs, scopes and other design fields mean unresolved. The candidates confer no capability.

[Session III roll review](../state/progression/roll-review.json) indexes one-based transcript lines. The explicit subset identifies unsupported tool attribution, including T51541, T53035 and T62010. The broader list includes randomization claims such as T83341. No independently verifiable tool record accompanies these claims. Preserve played outcomes provisionally. Never substitute new rolls, certify the old ones or infer XP from a narrated die.

[Session IV staging](../state/progression/session4.json) records Operation Rising Company at 13:35 and the maintenance pause at 17:25 on Day 272. The Ashen Mile remains active near Ashwatch. Neither stamp updates the committed Day 241 checkpoint. Garrun sets company priorities and schedules independently. Members may decline or choose individual goals. No supervision by Duskiel is required. Check [company coordination](../state/relationships/groups/crossroads-company.json) against the specific assessed members and trials before crediting any change. The plan itself records no elapsed work, coordination gain or cost.

## Future play

1. Use the person's actual governing profile, voluntary goals and verified starting balances. The same process covers adventurers, workers, merchants, scholars, students, service personnel and faction members. Unique beings and creatures require explicit compatibility evidence. Keep Theron's private and public identities, Level 16, unresolved rewards and [magic authorities](magic-progression.md) separate. Shadow Legion operations have their own authorizations. Ordinary activity grants no intelligence, intervention, protection, salvage or Legion work.
2. Resolve instruction, facilities, eligibility, competing duties and reservations through VLAS. Check fatigue, injury, access, willingness and instructor participation. Resolve tuition and physical consumption through VLEcS and VLILS. Record individual work and failure honestly. No credit for proximity, income, elapsed time, party membership or a scheduled activity.
3. Call [stage_batch](../scripts/advancement.py) only for verified played outcomes, in actor time order through an explicit cutoff. Provide complete private history, applicable duties and a trusted map keyed by actor and event. Each request selects those IDs, a fresh receipt ID and one allocation vector per gained level. The [synthetic examples](../tests/test_character_progression.py) show the VLAS pair, resource receipts and required proof. Deferred review follows the same path. A failed batch returns no changes.
4. Use the [award table](../state/progression/rules.json). Multiply the base by participation and difficulty percentages and round down once. Defaults credit direct work at 100% and support at 50%, with easy, standard and hard factors of 75%, 100% and 125%. Allow two credits per actor, repeated task and completion day. Use stable repeat keys across categories. Contract closure and combat need separate work intervals, event IDs, activities, contribution IDs and distinct evidence. Use dedicated owner evidence paths for separately credited work. Different contributors may cite the same shared event independently.
5. Cumulative level XP is 100 × L × (L − 1). At each crossing, take the floor of (attribute − 10) / 2 and count only positive modifiers. Add 5 plus CON to maximum HP and 5 plus INT and WIS to maximum MP using those modifiers. Species, class and individual growth overrides replace specified gains in that order. Then allocate two points. Only the next transition sees that allocation. Never replenish current pools or change defense or Guild rank through a level award.
6. Mundane skill XP requires its own supported amount within the award. Standard cumulative thresholds are 0, 50, 150, 350, 700 and 1,250. Verify alternate thresholds by skill and scale. Track theory, demonstration, learned capability and tested certification scope separately. Require a passed practical test with recognized authority for a tier or certification. At most one tier per demonstrated assessment. Specialization starts at mastery and preserves the cap. Route magical development through the existing [magic progression rules](magic-progression.md).
7. Keep [receipts](../state/progression/receipt-schema.json) and restricted evidence outside the public checkout. Reconcile the sheet and any affected owners together through the private shared-event ledger. Use a character claim matching the receipt ID. Confirm the batch only after the owner fingerprints, snapshots, event time, references and actor agree. Append corrections referencing superseded or reversed IDs. Never edit historical entries or replay expenses. Resolve a retrospective proposal only through separately authorized reconciliation with verified evidence and a new receipt.

## Retrieval and verification

The GM scene route returns only participating characters' review and recent receipt references. Keep approved reference IDs in the sheet's optional progression_refs and independent goals in training_goals. Pass private history directly to progression_view for an authorized audit. The local campaign viewer exposes Progression as a collapsed GM dossier section. The player directory retains its existing disclosure policy.

    python scripts/campaign_context.py --gm --level 2 --participant garrun-flintbeard
    python scripts/campaign_context.py --gm --level 4 --find garrun-flintbeard
    python scripts/character_progression.py
    python -m unittest discover -s tests -p test_character_progression.py
    python scripts/validate.py

## Session IV resolution

The [Day 277 administrative migration](../state/progression/day277-migration.json) supersedes the level and attribute previews above. Use current sheets for maxima. Elira’s revised provisional pair is 58 HP and 121 MP. Her original report was 60/121 and the Session IV implementation used 60/119. Keep the other reported feasible pairs provisional until actual allocation order and overrides are verified. The historical assessment rows remain unchanged for audit. Pass the migration receipts with private history to stage_batch. Require independent evidence for subsequent work and explicitly exclude any work absorbed into the baseline. Route earlier unresolved work through separate evidence review.
