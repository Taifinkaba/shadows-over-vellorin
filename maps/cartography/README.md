# The Living Atlas of Vellorin

Cartographic version **1.0** presents the permanently approved Worldforge V2.1 geography. [Open the visual review](previews/cartographic-design-review.md) to compare the maps and inspect actual Leaflet screenshots.

[The shared specification](design-system.json) defines theme defaults, terrain and kingdom colors, measured typography, approved feature-to-symbol references, reusable vector paths, line styles, zoom thresholds and ordered layers. Its schema and regression tests check that presentation stays separate from geography.

## Themes

| Theme | Typical frame |
|---|---|
| Royal Atlas | Default mortal overview and Tiravel |
| Sovereign Atlas | Political boundaries and keyed kingdom colors |
| Expedition Atlas | Roads, historical alignments and unverified access |
| Natural Atlas | Terrain patterns, rivers and watershed context |
| Estate Atlas | Ownership, proposed expansion and grounds |
| Settlement Atlas | Partial towns and regional settlements |
| Institutional Atlas | Greyhaven Valley and DSI Academy |
| Dungeon Atlas | Interior and dungeon frames when supported |
| Primordial Atlas | Worldroot, its vertical section and archive context |
| Astral Codex | Realm diagrams and dimensional connections |
| Eternal Star Atlas | Celestial Frontier and astronomical diagrams |
| Engineering Atlas | Eternal Barrier and Grand Arena |

## Render and inspect

```sh
python -m pip install -r requirements-dev.txt -r requirements-worldforge.txt
python scripts/build_cartography.py
python -m unittest discover -s tests -p 'test_cartography*.py'
cd tools/atlas-viewer
npm ci
npm run dev
```

Open http://127.0.0.1:4173. The default is effective V2.1 and the **Automatic** theme. Use **Zoom to Ashvale** for the dense estate and crossing cluster. A feature’s local map opens from its inspection panel. The viewer supports earlier geographical editions and the four historical painted sheets. Capture actual viewer snapshots with `node capture-cartography.mjs` from the viewer directory.

Map files live under [cartography/v1.0](../generated/cartography/v1.0/asset-index.json). At 360 and 600 pixels use their dedicated raster profiles or the live viewer. Small profiles keep map names at a legible size and omit labels that cannot be placed without crowding. Location search and tooltips still expose names. At wider widths labels can use extra space or leader lines.

## Chat maps

For exact rendering open the checked-in SVG or PNG. For interactive presentation retrieve one frame and use its presentation fields. The resulting reconstruction is an interactive rendering of the source coordinates. Display a current-location marker only if the latest checkpoint places Theron in that frame.

```sh
python scripts/export_chat_map.py --cartography --map vellorin --theme royal --width 600
python scripts/export_chat_map.py --cartography --map ashvale-inset
python scripts/export_chat_map.py --cartography --map dsi-academy
```

[World overview example](../exports/chat/cartography-v1.0/vellorin.json) · [Ashvale example](../exports/chat/cartography-v1.0/ashvale-inset.json). The CLI supplies the frame’s approved geometry, theme palette, symbol paths, layer order, text metrics, resolved labels and asset paths when a corresponding plate exists. Existing effective and historical draft exports are retained.

## Maintain the design

Modify style tokens or label metadata under a new cartographic version when the change is material. Maintain feature IDs and attach symbols only to supported source classifications. Clip decoration to sourced geometry and keep it out of searches, discovery, travel and game state. Any revision to geometry, scale, ownership, routes or knowledge needs separate evidence and an authorized spatial workflow. Retain previous painted, reviewed, approved and presentation editions.
