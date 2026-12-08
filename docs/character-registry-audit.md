# Character registry audit

The original implementation snapshot is preserved below. See [Phase II population enrichment](character-population-enrichment.md) for current coverage, recovery and design decisions.

The [machine-readable audit](/state/characters/completeness.json) contains one row per indexed character and creature, with owner references, candidate historical locations, structured fields, prose candidates, evidence flags, intentional unknowns and profile coverage. Current structured records were checked alongside relevant owner provenance, artwork, species and relationships. Literal name matches in archived checkpoints, handoffs, proposals and chronicles are triage leads. Review actual passages and possible namesakes before adoption.

## Coverage

| Audit metric | Count |
|---|---:|
| Indexed characters | 284 |
| Indexed creature records | 104 |
| Player-reviewed catalog entries | 75 |
| Significant Crossroads sheets enriched | 8 |
| Additional form and companionship profiles | 7 |
| Core structured physical profiles | 5 |
| Core structured combat profiles | 6 |
| Social profiles on indexed character IDs | 5 |
| People with formally approved reference portraits | 26 |
| Existing character-related artwork files | 42 |
| Possible identity conflicts or unverified progressions | 8 |
| Proposed character designs | 18 |
| Portrait candidates awaiting bytes and approval | 3 |

Core physical coverage means the listed species-appropriate essentials have corroborated or approved structured values. Core combat coverage means available sheet rank, level, resource values, DEF, attributes, abilities and skills are populated. These tests measure specific evidence dimensions, separate from completeness of every optional field.

The audit identified 892 identity, 1,892 appearance and 3,683 combat fields without structured support at this snapshot. Some have prose candidates or await applicability review. Missing fields are neither zero nor requirements for every individual. Available species-specific coverage includes humanoid and near-humanoid sheets, one Firbolg, 31 dragon records, 23 animal records, 11 construct records, 8 spirit records and additional lineage-specific sheets. The generated summary provides all category counts.

- `python scripts/character_audit.py --missing`
- `python scripts/character_audit.py --conflicts`
- `python scripts/character_audit.py --artwork-missing`

## Encyclopedia and authority

Use **People of Vellorin** from the atlas header. The same server publishes the reviewed directory and known relationship edges. Human-readable audit and local GM records have greater coverage than the encyclopedia. Public profiles require reviewed identities and approved fields. Duskiel’s directory entry uses the public perception and withholds underlying identity and statistics. Art and relationships are filtered before serialization. No client toggle can load a private profile.

Use `python scripts/character_context.py --faction crossroads-company`, `--location caelthorne` or `--species dragon` to select presentable references. Individual lookup supports compact, appearance, artwork, combat, social, professional, relationship, party, faction and history modes. The explicit `--gm-local` switch reads GM-reference owners locally by ID and preserves session-reference evidence. Private backends and secret owners remain outside this reader. See the [recovery report](character-recovery-report.md) and [design review](character-design-review.md).
