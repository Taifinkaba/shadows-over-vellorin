# Solar, lunar and astronomical cycles

The celestial queries use the [CampaignMoment clock](campaign-calendar.md) and return immutable projections. They can be called for a current, past or future minute. A projection carries no observation or gameplay authority. At the Session IV endpoint, Harvestfall 4, Year 862, 4:30 PM, the party's southern trade road location has no geodetic calibration in the reviewed atlas.

## Existing evidence and model authority

- The [observatory of First Light](../entities/locations/observatory-of-first-light.md), [Veiled Observatory](../entities/locations/veiled-observatory.md) and [exploration register](../entities/mechanics/worldroot-celestial-exploration.md) establish research and sites. The archived [world timeline](../archive/legacy-modules/codex/05-system-5-world-timeline-event-calendar.md) records Vaeltharion viewing stars. These sources supply no dated lunar phase, orbital fit or eclipse prediction.
- The [geographic directory](../entities/mechanics/world-geography.md) and [Worldforge atlas](../maps/README.md) use containment and Cartesian or schematic frames. The model requires explicit geographic degrees. North on a chart and local XY coordinates cannot establish latitude, the equator or a reference meridian.
- The [mythology](mythology-system.md) and [religion](religion-system.md) references preserve attributed cosmologies, independent beliefs and sourced practices. [Astral and Celestial Magic](../entities/mechanics/astral-and-celestial-magic.md) owns established magical effects. A celestial forecast can inform research, navigation, travel, ceremonies, wildlife or harvesting. Applying any effect still requires the corresponding owner and an actual play decision.

## Solar model

The model adopts Earth-inspired obliquity of 23.44° with a spherical horizon and uniform rotation. It interpolates ecliptic longitude linearly between northern reference points at 0°, 90°, 180° and 270°, including across the 365-day year boundary. Each marker is at 12:00 on the reference clock.

| Marker | Reference date | North starts | South starts |
| --- | --- | --- | --- |
| Equinox | Thawrise 20 | Spring | Autumn |
| Solstice | Suncrest 21 | Summer | Winter |
| Equinox | Goldleaf 22 | Autumn | Spring |
| Solstice | Winterveil 21 | Winter | Summer |

Season names follow the supplied hemisphere. At the equator or without latitude the season name is unset. These are astronomical reference intervals. Regional climate owns meteorological seasons independently.

The campaign clock is interpreted as mean solar time at an unnamed 0° meridian. East-positive longitude advances local mean solar time by four minutes per degree. Latitude is north-positive. The antimeridian uses −180° for both equivalent inputs. The model has no daylight-saving adjustment, equation of time, terrain horizon, observer altitude or variable atmospheric refraction.

Instantaneous position uses the continuous orbit and current reference-clock minute. Daily crossing times treat declination as constant at the date's modeled solar noon. Rises and sets use −0.833° geometric center elevation, a conventional apparent horizon accounting for a representative solar radius and refraction. Civil dawn and dusk use −6°. Nautical and astronomical twilight use −12° and −18°. The daily result reports minutes above each threshold and distinguishes crossings, continuous above-threshold conditions and continuous below-threshold conditions. Night duration is the complement of daylight, including twilight. Tangencies have zero crossing duration. The azimuth is clockwise from geographic north and is unset at the poles, zenith and nadir.

The daily table is centered on the solar transit assigned to the supplied reference date. Campaign timestamps and twilight offsets can cross reference-clock date boundaries. Convert each twilight endpoint with `daily.campaign_time(offset)`. Before the Year 1 epoch this returns `None`. A twilight band with no interval is an empty tuple, while an unknown daily table is `None`. Without longitude the date's reference noon gives an approximate duration at known latitude. Full timing and sky position require both coordinates.

## Lunar model

The simulation adopts one primary moon on a circular, coplanar approximation, with a 29.53-day mean synodic period. In the absence of a dated phase observation it sets Year 1, Day 1, 00:00 to new moon. The epoch is a model convention. Phase age is continuous on the campaign minute scale. The eight names are centered at equal eighths of the cycle. Illuminated fraction follows `(1 − cos(elongation)) / 2`. Waxing or waning follows the exact half-cycle boundaries. Next major phases are strictly future and rounded up to the first campaign minute at or after the model crossing.

When coordinates are available, the approximate lunar ecliptic longitude is the Sun's model longitude plus the lunar elongation. The model converts that position to elevation and azimuth, then checks crossings at the 0° geometric horizon, minute by minute on the reference clock date. It accounts for the preceding minute where the calendar permits it. Grazing events shorter than the sample interval can be missed. Inclination, eccentricity, varying orbital velocity, parallax, lunar disk size and refraction are unresolved. Rise/set, position and potential visibility are coarse estimates. The coplanar geometry supplies no eclipse prediction.

## Illumination and coastal inputs

`astronomical_illumination` returns the solar contribution, lunar contribution, combined score and solar light category. The solar score rises cubically with the normalized elevation between −18° and −0.833°, clamped to 0 and 1 outside that interval. The lunar contribution is 0.1 times the illuminated fraction and the positive sine of lunar elevation. The combined score is the larger of the two. This dimensionless scale is a simulation convention, separate from clear-sky photometry and actual visibility. Weather, clouds, fog, precipitation and terrain belong to their own systems. The exposure, combat and travel rules remain their own authorities.

`tidal_inputs` provides the phase, model lunar position when available and `abs(cos(elongation))` as a relative alignment factor. Values at or above 0.9 are labeled near syzygy and at or below 0.1 near quadrature. A caller can attach an optional region ID and regional numeric parameters for a future coastal model. Local tide heights and timings require independent region calibration and orbital evidence.

## Event scheduling

`upcoming_events(start, end, schedules=())` returns instances starting in the half-open interval. Start the query earlier when looking for events already in progress. The built-in registry contains four annual seasonal markers, modeled at reference noon with a one-minute marker interval. Caller-owned schedules carry a stable ID, event type, initial start and end, visibility region, orbital or scheduling basis, prediction status, verification status and source references. An occurrence ID includes its absolute start minute.

Supply a `DateRule` anchored at the initial start for events like a sourced annual meteor shower. The rule supplies occurrence starts. The initial start-to-end duration applies to all recurrences. Use separate occurrence records for observations supported by independent evidence. Future callers can use `rare alignment` or `other` for sourced events and include the provenance. The built-in registry supplies no canon meteor showers or rare alignments.

Eclipse entries require a separate, sourced `EclipseGeometry` within the event window. Solar eclipses require modeled or verified conjunction, lunar eclipses opposition, and both require the node distance within the source model's angular limit. A qualifying phase or daily position query never generates an eclipse. Visibility comes from the event's source, with an explicit unknown value if unresolved. Each eclipse needs its own independently supplied geometry.

## Queries and precision

```python
from scripts.astronomical_events import upcoming_events
from scripts.campaign_calendar import CampaignMoment
from scripts.celestial_cycles import (
    Geography, astronomical_illumination, lunar_conditions, lunar_day,
    lunar_phase, solar_conditions, solar_day, tidal_inputs,
)

moment = CampaignMoment.from_month(862, "Harvestfall", 4, 16, 30)
site = Geography(latitude=45, longitude=-30)  # Synthetic coordinates.
day = solar_day(moment, site)
conditions = solar_conditions(moment, site)
phase = lunar_phase(moment)
moon = lunar_conditions(moment, site)
crossings = lunar_day(moment, site)
light = astronomical_illumination(moment, site)
events = upcoming_events(moment, moment.add(days=100))
coast = tidal_inputs(moment, site, region_id="synthetic-coast")
```

Missing-input reasons are exposed through each result's `uncertainty` or its `geography.uncertainty`. The same model limitations apply with complete input. Solar crossings round to the nearest minute, lunar crossings report the first sampled minute, and phase predictions round forward by less than one minute. Synthetic tests allow one minute for expected durations and phase timing, 0.01 percentage point for the quarter illumination and 0.26° for adjacent-minute solar elevation across rollover. These are computational tolerances within the model. Calibrated coordinates, lunar observations, ephemerides and visibility paths would be needed to establish accuracy against Vellorin's sky.
