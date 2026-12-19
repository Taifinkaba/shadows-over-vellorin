# Regional climate and seasons

The climate registry describes expected regional conditions and records the evidence behind them. A climate query takes a [campaign moment](campaign-calendar.md) and an explicit region ID. It opens no scene, generates no weather observations, and writes no campaign records.

## Meteorological reference

The Northern Hemisphere temperate reference follows the existing twelve-month calendar.

| Season | Months | Annual days |
| --- | --- | --- |
| Spring | Thawrise, Rainbloom, Greenwake | 60–151 |
| Summer | Suncrest, Highsun, Emberwane | 152–243 |
| Autumn | Goldleaf, Harvestfall, Mistfall | 244–334 |
| Winter | Winterveil, Frostdeep, Snowwane | 335–365 and 1–59 |

Southern temperate references use the same boundaries and reverse the season labels. Regional calendars may have different start days. Wet and dry phases may be the primary season cycle or a separate cycle alongside the regional seasons. A region may also specify year-round normals. Meteorological boundaries describe a climate convention. Astronomical seasons and their boundaries belong to the solar and lunar work. Original labels in chronicles, archives and handoffs retain their recorded meaning.

Progress counts calendar days from the beginning of the season. Day one is 0% elapsed, with early below 40%, middle from 40% up to 70%, and late from 70%. The next season starts at midnight on the transition date. Winter spans the year rollover. These stage cutoffs place Harvestfall 4, the 34th day of reference autumn, in early autumn.

## Regional evidence and climate classes

The [registry](../state/climate/registry.json) records five approved realm descriptions. Valedorn, Elyndor and the Rivermere League have broad temperate terrain descriptions. The Ironhollow Holds support the highland category for their mountain terrain, with alpine extent unresolved. Frostmarch has a cold upland description and winter snow. Its specific climate class remains unresolved. The records do not supply measured latitudes, elevations, coastal distances, or seasonal temperature and precipitation normals.

The [schema](../state/climate/registry.schema.json) registers temperate oceanic, temperate continental, humid subtropical, Mediterranean, tropical rainforest, tropical seasonal, savanna, semi-arid, desert, boreal, subarctic, tundra, polar, and highland/alpine. These classes identify climate types. Calendar bounds, modeled normals, and geography are explicit profile inputs. Climate classes do not supply those inputs automatically.

Use the [geography directory](../entities/mechanics/world-geography.md), the [approved map evidence](../maps/README.md), realm and settlement owners, and [ecology and habitat records](ecology-system.md) within their documented scopes. Relative direction on a map or a map grid does not establish planetary latitude or hemisphere. A settlement, habitat, or road does not acquire a climate profile from a suggestive name, an illustrated map, or an uncertain containment edge. For new entries, reuse the established region ID, record supporting repository paths and verification status, and leave unknown values null. Unverified geography or normals require separate evidence or approval before adoption.

## Climate normals and geography

Profiles can record low and high bounds in degrees Celsius and millimeters of precipitation per day. The precipitation range represents a daily rate for the modeled period. It does not specify when rain or snow falls, and cannot be read as a storm or accumulation forecast. The query linearly blends neighboring seasonal midpoint ranges, including across the year boundary, using the supplied time of day. A missing endpoint leaves the associated range unknown until a supported anchor or interval is reached.

A non-null `normal_reference` opts the profile into the configurable geography model. Use it only when the supplied normals are a baseline that does not already incorporate those influences.

| Input | Default modeled influence |
| --- | --- |
| Exact latitude plus baseline latitude | The temperature range translates down by 0.45 °C per extra degree from the equator. |
| Exact elevation plus baseline elevation | The temperature range translates down by 6.5 °C per kilometer above the baseline. |
| Ocean distance | At the coast, the summer and winter temperature differences from the anchor mean are scaled by 0.75. The effect tapers to zero at 150 km. |
| Continental interior | Seasonal temperature differences from the anchor mean are scaled by 1.25. |
| Mountain influence | Precipitation range is multiplied by 1.15 where an uplift effect is supported. |
| Rain shadow | Precipitation range is multiplied by 0.60 where a rain shadow is supported. |
| Forest cover | The modeled temperature range shifts by −1 °C where forest cover is supported. |
| Wetlands and major rivers | Local adjustments can be configured if supported. Both defaults are neutral. |

These coefficients are configurable modeling assumptions and carry no verified Vellorin measurements. Apply the factors only to the profile's sourced geographic scope. Latitude and elevation bands remain uncertainty and are never reduced to invented point estimates. Seasonal moderation requires a full set of temperature anchors. For custom cycles, `season_cycle` accepts dated boundaries. Use `temperate` with a known hemisphere, `moisture` with a defined `moisture_cycle`, or `year-round` for a static normal with no transition. An equatorial hemisphere value denotes a region at or spanning the equator. Set the field to null when the hemisphere is unresolved.

## Read-only queries

```python
from scripts.campaign_calendar import CampaignMoment
from scripts.regional_climate import ClimateRegistry, reference_season

moment = CampaignMoment.from_month(862, "Harvestfall", 4, 16, 30)
reference = reference_season(moment)
registry = ClimateRegistry.load()
profile = registry.regional_climate("ironhollow-holds")
regional = registry.query("ironhollow-holds", moment)
```

`query` returns a detached profile, season and moisture phase, temperature and precipitation normals, environmental tendencies, applied geography factors, and unresolved geography fields. The season objects expose their next phase name and start as a `CampaignMoment` where applicable. An unmatched region or unresolved cycle returns null for its seasonal result. Pass `reference_season` explicitly when a reader wants the calendar reference. General tendencies such as snowmelt, harvest, or frost describe conditional environmental patterns. A query cannot schedule an event or supply character knowledge.

Session IV is **ENDED** at Year 862 Day 277, Harvestfall 4, 4:30 PM, on the southern trade road with the returning caravan. Its date yields **early autumn** on the northern temperate reference. The road's regional climate and observed conditions are unresolved.

The API is available to future weather, clothing, exposure, travel, agriculture, ecology, economy, and NPC scheduling. These systems own their own decisions, action costs, and observations. Solar and lunar cycles and holidays and cultural calendars can consume the same campaign clock from their own modules. There are no shared implementation, index, or workflow edits with those parallel tracks. Parallel branches may update the changelog and preservation revision order. When reconciling branches, retain both changelog entries and order the fingerprint manifests against the actual common base.

Run the dedicated validator with `python scripts/regional_climate.py`. The routine tests also validate the checked-in registry and exercise the calculations with synthetic climates.
