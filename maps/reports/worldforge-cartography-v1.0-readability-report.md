# Living Atlas readability

Chromium measured the actual label boxes in 24 captures. Each tested viewport had zero intersecting label boxes and zero horizontal page overflow. The snapshots cover 360, 600, 1024 and 1920 CSS pixels. Dedicated static profiles use the same layout rules at their output width.

| Viewport | Royal | Ashvale | Estate | DSI Academy | Worldroot | Eternal Barrier |
|---|---:|---:|---:|---:|---:|---:|
| 360 px | 8 | 14 | 9 | 8 | 5 | 2 |
| 600 px | 14 | 9 | 16 | 8 | 9 | 2 |
| 1024 px | 26 | 11 | 24 | 8 | 10 | 2 |
| 1920 px | 35 | 10 | 27 | 8 | 11 | 2 |

Map names use 13–15 px serif text in the tested profiles, with 12 px available for river labels. Layout uses stored DejaVu Serif glyph advances, a margin for font fallback, multiline text and extended callouts in dense regional views. SVG and PNG draw a thin paper-colored halo behind the foreground glyphs. Leaflet uses lightweight text shadows. Theme foreground and paper colors passed the 4.5:1 contrast check.

Caelthorne, Eastrun, Briarfall Crossing and Greyhaven Mill appear in the narrow Ashvale raster profiles. Wider profiles also label Ashvale Estate, Ashvale Lodge, Theron’s Commercial Estate and Greyhaven Valley separately. DSI Academy is inspected in its own institutional frame. Its parent attachment remains unmeasured. A narrow viewer can reveal additional nearby names by zooming, hovering or searching. Engineering markers retain tooltips and inspection details while dense node labels stay off the plate.

Straight labels are the default. The Natural Atlas can rotate river labels gently to follow the approved line. Forest, range and ocean names do not use general curved text placement in this edition. Dark and light palettes share the same layout rules. Exact raster typography can vary with system fonts, so use the supplied PNG for a matching image.
