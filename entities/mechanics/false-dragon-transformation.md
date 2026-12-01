---
id: false-dragon-transformation
type: mechanics
status: canon
visibility: gm-reference
source_refs:
- changes/chronicles/year860-day60-worldroot-equilibrium.md
- archive/session-handoffs/year860-day60-player-handoff.txt
---

# False Dragon transformation

Retain Theron's original transformation under the name False Dragon.

The former name False True Dragon Force is superseded.

This is an original battlemage transformation, entirely separate from Dragon Slayer biology and Dragon Force progression.

### False Dragon

Mastery: 5/5.

Activation: 90 personal MP.

Upkeep: 15 MP/minute.

Functions:

- Draconic shadow aura.
- Gravity-assisted physical reinforcement.
- Atmospheric movement assistance.
- Intimidation.
- Coordinated magical and martial combat.

No automatic biological transformation or additional undocumented attribute bonuses.

### False Dragon: Ascendant

Mastery: 5/5.

Activation: 180 personal MP.

Upkeep: 45 MP/minute.

| Effect | Bonus |
|---|---:|
| Effective STR | +8 |
| Effective DEX | +6 |
| Effective CON | +8 |
| Effective DEF | +25 |
| Physical force output | 1.5× |
| Magical output | 1.25× |
| Aerial acceleration | +30% |

These are temporary effects.

Ascendant replaces the original False Dragon state while active. Their activation bonuses and upkeep do not stack.

Do not multiply the same reinforcement twice. Apply the physical multiplier once to appropriate resolved physical output.

Individual spells retain their costs.

Maximum personal mana and maximum HP are not multiplied.

### Silent Ascendant

Internal reinforcement with concealed outward mana presence.

### Released Ascendant

Full outward magical presence and draconic aura.

### Related techniques

Awakening of the False Dragon, mastery 5/5, costs 40 personal MP for controlled mana-pressure release beyond the active transformation.

Death of Presence, mastery 5/5, costs 55 personal MP per sequence. Combines suppression, concealment, atmospheric control and spatial movement.

These forms and abilities do not unlock Dragon Slayer or Chronos Eye.

```transformation-registry
{
  "false_dragon": {
    "activation_mp": 90,
    "upkeep_mp_per_minute": 15,
    "mastery": 5
  },
  "ascendant": {
    "activation_mp": 180,
    "upkeep_mp_per_minute": 45,
    "mastery": 5,
    "temporary": {
      "str": 8,
      "dex": 6,
      "con": 8,
      "defense": 25,
      "physical_percent": 150,
      "magic_percent": 125,
      "aerial_acceleration_percent": 130
    },
    "modes": [
      "silent",
      "released"
    ]
  },
  "current": null,
  "stacking": false,
  "dragon_slayer": false
}
```
