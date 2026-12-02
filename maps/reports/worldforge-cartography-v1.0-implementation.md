# Living Atlas implementation

Living Atlas v1.0 is a presentation edition of approved Worldforge V2.1. The [design specification](../cartography/design-system.json) defines 12 themes, 48 reusable vector symbols, the Classic Parchment & Ink terrain palette, seven stable political colors, measured serif labels, operational line styles and nine ordered map layers.

The rendering path loads approved geography, applies the existing player filter, resolves styles and lays out a viewport. SVG renders that scene and CairoSVG rasterizes the same SVG. Leaflet uses the shared specification and asks the same layout engine for label placement as the viewport changes. Its vector overlays preserve search, inspection, layer switches, nested navigation and route planning. The GPT command emits one frame and its presentation metadata. The exact checked-in images remain available for faithful display.

The default is Royal Atlas. Sovereign emphasizes political boundaries, Expedition highlights route alignments, and Natural Atlas emphasizes approved terrain. Local frames select Estate, Settlement, Institutional or Dungeon as appropriate. Worldroot, dimensional realms, celestial geography and engineering diagrams have dedicated themes. An unplaced or incomplete frame preserves its approved limits.

The [visual review](../cartography/previews/cartographic-design-review.md) includes 57 map plates, reference sheets, comparison plates, narrow and wide raster profiles, and 24 real Leaflet screenshots. The [full asset index](worldforge-cartography-v1.0-asset-index.json) records formats, dimensions and provenance. The [geometry audit](worldforge-cartography-v1.0-geometry-preservation.json) pins the protected files to the merged approval baseline.

The campaign remains **Year 860 Day 365, 23:58, ENDED**, at Ashvale Grand Arena. The checkpoint, both finance ledgers, entity records, prior map assets and prior chat exports match the merged approval baseline byte for byte. No new travel modifiers or map-derived discovery changes were applied.
