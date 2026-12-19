# Holidays, cultural calendars and personal events

The [holiday registry](../state/holidays/registry.json) records the approved stage 7 holiday definitions. It uses the [Living Calendar](campaign-calendar.md) for date rules, and the campaign checkpoint remains the current clock. Registry dates are available for projection from Year 862. The dates describe opportunities to celebrate. A schedule, invitation, or projection supplies no evidence of attendance or completion.

| Definition | Recurring date |
|---|---|
| Dawn of Renewal | Frostdeep 1 |
| Festival of Hearts | Snowwane 14 |
| Spring Awakening | Thawrise 20 |
| Worldroot Day | Rainbloom 22 |
| Remembrance of the Fallen | Last Monday of Greenwake |
| Festival of the Long Sun | Suncrest 21 |
| Day of Free Kingdoms | Highsun 4 |
| Day of the Artisan | First Monday of Goldleaf |
| Night of Spirits | Harvestfall 31 |
| Feast of Gratitude | Fourth Thursday of Mistfall |
| Festival of the Long Night | Winterveil 21 |
| Festival of Giving | Winterveil 25 |
| Grand Festival of Dragons | Winterveil 27–31, Annual Days 361–365 |
| Last Lantern | Winterveil 31 |

The Long Sun and Long Night dates are fixed cultural dates. Local adoption of Day of Free Kingdoms can reflect each kingdom's own civic history. Last Lantern is a year-end tradition available for future adoption. Historical year-end festivities retain their existing names and provenance, and a host can choose whether to combine activities on a shared date. See the [estate's festival history](../entities/locations/therons-commercial-estate.md) and the [Year 860 festival record](../entities/mechanics/grand-festival-of-dragons-year860.md).

## Participation and sourcing

The public catalog exposes available definitions. A local query only returns traditions whose recorded participation scope matches the context. The new definitions have no local adoption assignments yet. The historic estate hosting record supplies the Grand Festival's documented business scope. That scope provides festival context for the estate, while specific hosts and plans remain with their source owners.

Each adoption row carries evidence and identifies a worldwide, continental, kingdom, regional, settlement, religious, cultural, species, guild, professional, family, personal, or business scope. Supply the verified owner IDs for applicable scopes. A row with several dimensions requires a match in all of them. Multiple IDs in one dimension or multiple rows express alternatives. A worldwide row requires its own evidence. Place hierarchy and affiliations come from the existing authority, and a missing value leaves eligibility unresolved. Geography and affiliations do not establish attendance, beliefs, or consent. Use the [cultural system](cultural-system.md), [religion register](religion-system.md), [geography](geography-and-travel.md), [guilds](guild-system.md), [character records](character-maintenance.md), and [relationships](relationship-system-guide.md) to assemble this context without inferring affiliations from a name or species.

Traditions and typical details are optional and scoped. A description may include meals, feasts, dances, music, performances, religious observances, memorials, decorations, costumes, gifts, markets, parades, crafts, sport, competitions, and charity. Magical displays need their own supporting canon and permissions. Omit food, drink, dress, gift, or participation details when local evidence is unavailable.

## Querying holidays and commitments

```python
from scripts.campaign_calendar import CampaignMoment
from scripts.cultural_calendar import holiday_occurrences
from scripts.holiday_registry import load_holidays

today = CampaignMoment(862, 277, 16, 30)
through = today.add(days=90)
definitions = load_holidays()
catalog = holiday_occurrences(definitions, today, through, catalog=True)
local = holiday_occurrences(
    definitions, today, through,
    context={"business": {"therons-commercial-estate"}},
    include_preparation=True,
)
```

Both query APIs use half-open ranges and return overlapping occurrences in start order. `window.start` and `window.end` bound the activity. Enable `include_preparation` to include the window from `window.preparation_deadline` through the end. This can return an event whose start lies beyond the requested end. `days_until` counts signed date boundaries from the query's start to the event's start. For starts-only reports, filter by `today <= item.window.start < through`. To check conflicts, compare actual activity intervals after excluding cancelled entries and overlapping preparation windows where preparation does not reserve the time.

`ScheduledEvent` wraps a `Schedule` for birthdays, anniversaries, appointments, reminders, community activities, and particular holiday celebrations. Use `DateRule("once", …)` for a one-time event and the existing recurring rules for proven repeating commitments. Set `Schedule.annual_month` with an nth-weekday rule to repeat once a year in the named month. Set `duration_minutes` for timed appointments, or use the original day duration for all-day commitments. For unknown birthdays and anniversaries, preserve the evidence gap using `Schedule()`, or omit the entry until a source supplies the date. Never derive an unknown date from a known age or a relationship label. Use `related_owner_ids` and `source_refs` to point back to the existing character, relationship, or scheduling authority.

`event_occurrences` exposes public events and events visible to the exact viewer persona. The organizer, explicit private readers, and individually invited personas can see the entry. An invitation has a separate pending, accepted or declined response. A declined invitation remains visible to its recipient and records no attendance. Query results omit invitation lists and underlying source records. Do not expand a persona ID to aliases. Theron, Duskiel, and Venom require separate explicit access. Keep private calendar data and invitation receipts in authorized private storage. The published JSON registry only accepts public holiday definitions.

A specific gathering may point to its definition through `holiday_id`. To cancel, move, or complete an occurrence, supply an evidenced `EventChange` keyed to its original start. A move preserves preparation lead time and duration, including when it crosses the query boundary. Other occurrences retain their dates. Scheduled results are the default. Provide `statuses={"scheduled", "cancelled", "completed"}` for a visible history. Completion describes a sourced outcome and never infers who attended. Reconcile actual outcomes through the [shared event ledger](shared-event-ledger.md) and original owners.

A `Schedule` can carry `celestial_kind` and `celestial_ref` for a full moon, new moon, solstice, equinox, meteor shower, or eclipse. It remains unresolved until the astronomy authority supplies a date. An authorized caller can attach a sourced one-time rule for that occurrence. The calendar does not require the climate or astronomy branches or compute astronomical dates.

## Grand Festival plans and downstream use

The recurring Grand Festival definition uses Annual Days 361–365. The separate [Session IV plan](../state/session4.json) preserves the proposed Day 359 delivery (Winterveil 25) and Day 361 opening, with the supplier replies and delivery unconfirmed. Its staffing, investments, correspondence and finances remain with their existing owners. The calendar neither imports this plan as a confirmed event nor rewrites year-specific festival records such as the [Year 859 record](../entities/mechanics/grand-festival-of-dragons-year859.md).

Businesses and NPC scheduling can use calendar results alongside definition metadata for preparation, potential closures, seasonal demand, local travel advice, and schedule conflicts. Player and NPC participation remains voluntary. Organizers can schedule public or private gatherings, invite individuals, or arrange independent celebrations. All queries are read-only. They produce no attendance, transactions, deliveries, staffing, XP, relationship changes, or time advancement.

Run `python scripts/validate.py` to validate the public registry with the campaign. The [synthetic suite](../tests/test_cultural_calendar.py) exercises calendaring and persona boundaries with fictional records and checks the registry against the original festival and campaign authorities.
