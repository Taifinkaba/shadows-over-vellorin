---
id: independent-magical-flight
type: mechanics
status: canon
visibility: gm-reference
source_refs:
- changes/chronicles/year859-day74-beyond-the-veil.md
- archive/session-handoffs/year859-day74-player-handoff.txt
---

# Independent magical flight

Certified during Days 49–52.

- Ordinary sustained speed: 120 mph.
- Advanced sustained speed: 240 mph.
- Maximum tested burst speed: 360 mph.
- Maximum tested burst duration: 10 seconds.

| Mode | Activation | Upkeep |
|---|---:|---:|
| Levitation | 20 MP | 2 MP/min |
| Wind Flight | 25 MP | 4 MP/min |
| Sky Sovereign Flight | 45 MP | 9 MP/min |
| High-speed burst | 35 additional MP | Per burst |

Flight requires sufficient mana, suitable atmosphere and active control.

Spatial magic can supplement movement but does not automatically remove environmental restrictions.

Theron can fly independently without a mount.

Astraea remains his companion, long-distance mount and independent combat partner.

### Aerial combat combinations

All at initial proficiency 1/5:

- Sovereign Skyblade: Twin Runeblade combat while airborne.
- Phantom Tempest: Shadow concealment and high-speed flight.
- Celestial Wind Dominion: Gravity and atmospheric manipulation.
- Chronal Skybreaker: Temporal acceleration and aerial movement.
- Abyssal Windblade: Wind strikes and selective Void disruption.

```flight-certification
{
  "ordinary_sustained_mph": 120,
  "advanced_sustained_mph": 240,
  "burst_mph": 360,
  "burst_max_seconds": 10,
  "modes": {
    "Levitation": {
      "activation_mp": 20,
      "upkeep_mp_min": 2
    },
    "Wind Flight": {
      "activation_mp": 25,
      "upkeep_mp_min": 4
    },
    "Sky Sovereign Flight": {
      "activation_mp": 45,
      "upkeep_mp_min": 9
    }
  },
  "burst_additional_mp": 35,
  "requires_suitable_atmosphere": true,
  "requires_active_control": true
}
```
