# Persistent weather and environmental conditions

Weather uses the [campaign clock](campaign-calendar.md), [regional climate](regional-climate.md), and [celestial projections](celestial-cycles.md). Their owners still supply dates, climate normals, and astronomical conditions. The [weather schema](../state/weather/schema.json) defines the weather settings and session state.

| Record | Authority |
| --- | --- |
| Regional climate normals | Expected ranges from the climate registry. |
| Current simulated conditions | The active region record in an authorized weather snapshot, with a stable ID, geographical scope, expected expiry, provenance, and verification status. |
| Weather system | An event with an origin, affected regions, expected duration, intensity, development stage, and evidence for any shared footprint. |
| Observations | Reported or verified measurements with a source, timestamp, validity window, and recipient scope. A partial report leaves unmeasured fields unknown. |
| Forecasts | Time-limited predictions issued from a specified source. Stored separately from conditions and observations. |
| Environmental consequences | Weather retains physical ground conditions. Travel, inventory, character, and other owners record consequences from their own authorized resolutions. |
| Historical evidence | References to existing evidence. Live simulation never fills gaps in chronicles or archived weather. |

## State and authorized progression

The checked-in [initial state](../state/weather/state.json) is unestablished. Keep active simulation saves, random seeds, and restricted observations in the private session workspace. The model returns a candidate state or serialized bytes. The caller commits reviewed weather bytes alongside the existing session packet and checkpoint, starting from the retained prior snapshot. Keep simulation settings and climate inputs with the revision of any replay. A changed model or changed input authority can alter unplayed future transitions, while saved periods record the conditions actually generated.

- At START SESSION, restore the saved candidate using `WeatherModel.restore(path)`. The private handoff takes `--weather-state PATH` and an optional `--weather-region REGION`. A saved timestamp that differs from the checkpoint is flagged for review. Both the handoff and player context are read-only.
- To initialize during play, call `model.initialize(state, moment, seed=seed, regions=region_ids, authorization_ref=receipt, ground=measured_or_approved_baseline)`. Reuse the saved seed. Add a newly entered region with `establish_regions` at the current authorized instant. Established regions keep their existing conditions.
- Resolve an authorized interval with `advance(state, start, end, authorization_ref=receipt)`. Both endpoints come from the existing campaign clock. The weather snapshot holds an as-of position on that clock and cannot advance it. Split intervals longer than the configured limit, which defaults to 31 days. Hourly physical integration and explicit period boundaries avoid minute-by-minute simulation. Partial intervals carry to the next clock hour. Equivalent splits produce the same modeled sequence for the same seed, prior state, inputs, and rules.
- At END SESSION, `model.close(state, last_played)` validates the exact final played instant and prepares JSON bytes for the private save. Preserve observations, forecast disclosures, ongoing periods, ground state, and transition evidence. Resolve actual gameplay effects against their normal owners. Save eligibility confers no action authorization.

## How weather evolves

Weather patterns are discrete periods with configurable rules. Their duration and precipitation behavior vary by type. A passing shower can last hours, while a drought, cold snap, or heat wave can persist for days. Selection uses the stable seed, region ID, and scheduled start together with climate normals, moisture phase, eligible terrain and coastal context, and the previous period. The default severe-weather draw is 2.5% of eligible selections. A pattern only enters that draw when its climate and modeled conditions support it. The settings accept per-pattern duration ranges in hours. Wet or dry seasonal phases can lengthen compatible periods within those ranges. Default pattern rates and durations are explicit rules in [weather_rules.py](../scripts/weather_rules.py). The seed is for reproducible simulation, with no access control role.

A nearby region can join a compatible existing rain or snow front at its own transition when a sourced link establishes related geography. The record identifies the link and shared regions. There is no route, velocity, or direction inferred from this relationship. The [settings](../state/weather/settings.json) contain no canonical region links, longitude overrides, drainage assumptions, or generic climate assignments at this release. Any later generic profile must cite approval, be explicitly attached to a known region, and identify which missing inputs derive from the simulation assumption.

The temperature curve consumes climate normals already adjusted for factors such as elevation. It uses actual modeled sunrise and sunset, a peak near two hours after solar noon, cloud moderation, and gradual blending of thermal offsets over the first three hours of a period. Polar days and nights use the solar elevation curve. Wind affects apparent temperature and evaporation. Precipitating patterns affect temperatures through their cloud and thermal settings. The daily range is an estimate for the active pattern. Missing solar coordinates leave the hourly temperature unknown, even when a climate-normal range is available. Wind direction and pressure are left unknown by the generator and can be added by a supported observation.

Astronomical illumination and lunar phase come from the celestial owner. Clouds can obscure the moon, and clouds, precipitation, and darkness can constrain visibility. The view includes atmospheric visibility separately from modeled unlit visibility. Real navigation also depends on light sources and route knowledge.

## Ground conditions and warnings

Precipitation adds liquid or frozen material. Terrain and sourced drainage govern how long wetness and standing water persist. Heat and wind increase evaporation. Thermal thresholds drive freezing, thaw, snowmelt, and ice persistence. Recorded snow, ice, and water are **millimeters of liquid equivalent**, with no assumed snow-to-depth ratio. A sustained cold snowpack can be marked packed in the model. Actual traffic compaction, river flow, road closures, and campsite access need their own evidence.

A rain period can leave a muddy road after its precipitation stops. Warnings derive from the modeled temperature, wind, visibility, severe pattern, and ground evidence. Flood risk is a warning subject to local drainage and water data. Weather warnings inform the decision. Travel and other activities are resolved using their existing owners.

## Queries and disclosure

| API | Result |
| --- | --- |
| `snapshot(state, region, moment)` | GM conditions, modeled temperature, apparent temperature, scope, persistence, warnings, light, and physical ground inputs. The as-of clock must match for a current simulation view. |
| `forecast(state, region, moment, hours=24)` | A prediction based on current persistence and the climate range around the horizon. Choose up to 168 hours, including 3, 24, 72, and 168 hours. Confidence generally falls and the temperature interval widens over time. It cannot preview future seeded draws or recorded transitions. |
| `observe(...)`, `share_forecast(...)` | Explicitly record a scoped report or prediction supported by observation, a local specialist, or an established ability. |
| `public_view(state, region, moment, persona)` | Accessible observations and qualitative predictions. A forecast’s exact probabilities and hidden generated conditions stay in the GM view. A specialist or ability still needs independent setting evidence. |
| `environment_inputs(projection)` | Physical inputs for later clothing, shelter, agriculture, ecology, economy, and NPC systems. It includes frost, drought, wetness, and exposure context while leaving actual shelter and water availability unresolved. |
| `living_travel.weather_inputs(projection)` | A single set of VLTS condition inputs and relevant traction, navigation, crossing, campsite, and animal care indicators. Garrun retains independent authority over Crossroads travel. |

Use `python scripts/campaign_context.py duskiel --topic weather` for the compact scene projection. A trusted caller can pass a validated private save to the scoped context API and specify a verified region to show authorized observations. The default scene has no verified weather region. The northern temperate calendar shows **early autumn** on Harvestfall 4. Session IV is ended at **Year 862 Day 277, 4:30 PM**. The actual southern trade road weather and temperature are unestablished.

Internal units are Celsius, kilometers, millimeters, meters per second, degrees clockwise from north, relative percentages, and hectopascals. `display_units(..., imperial=True)` converts supported values to Fahrenheit, miles, inches, and miles per hour. Unknowns stay null. Forecasts are estimates, and reference assumptions never establish observed weather. Clothing performance, animal tolerances, shelter or supply access, agricultural production, NPC work, and economy remain with their respective authorities.

Use `python scripts/weather.py` to validate the checked-in weather settings and state. Routine tests exercise reproducible synthetic conditions, without importing new historical observations.
