# Living Atlas validation

| Command or check | Status | Result |
|---|---:|---|
| `python scripts/validate.py` and `python -O scripts/validate.py` | 0 each | 518 entity records, 41 archive modules, valid checkpoint |
| `python scripts/validate_maps.py` | 0 | Historical V1 and V2 and approved V2.1 passed |
| `python -m unittest discover -s tests -p 'test_worldforge*.py'` | 0 | 19 passed |
| `python -m unittest discover -s tests -p 'test_cartography*.py'` | 0 | 6 passed |
| Full Python suite in two parallel batches | 0 and 1 | 257 of 258 passed initially. The owner fingerprint check flagged a change to root agent documentation. |
| `python -m unittest test_preservation test_cartography` after the fix | 0 | 9 passed. Root agent documentation restored and atlas instructions moved to the maps directory. |
| `python scripts/build_cartography.py` | 0 | 98 standalone SVG outputs and 98 raster images |
| `npm ci --cache /tmp/cart-npm-cache` and `npm test` | 0 each | Dependency install and Chromium smoke passed |
| `node capture-cartography.mjs` | 0 | 24 real Chromium captures with measured label boxes |
| Protected-source comparison and asset parse | 0 | 220 image files, valid SVG references, byte-identical protected sources |

Earlier browser runs exposed a selector that still targeted the previous Leaflet overlay pane, an initialization issue during first fit, and a capture timing issue. These were corrected before final browser testing. CairoSVG required separate text elements for the halo and foreground to preserve legibility. Using a writable cache resolved initial Fontconfig cache warnings. The campaign validator retains its existing notice of 18 pending quest answers and 14 clue-route slots.

The viewport captures exercise Royal Atlas, Ashvale, the Commercial Estate, DSI Academy, Worldroot and Eternal Barrier. The existing browser suite also exercises edition switching, design approval display, local frame navigation, discovery filtering, and route calculations. See the [readability report](worldforge-cartography-v1.0-readability-report.md) for measured results and limits.
