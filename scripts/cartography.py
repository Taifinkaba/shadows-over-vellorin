"""Presentation of the approved atlas in SVG, Leaflet and structured chat."""
from html import escape
import math

if __package__:
    from .worldforge import ACTIVE_EDITION, MAPS, approved, edition_inputs, load_atlas, player_export, read
else:
    from worldforge import ACTIVE_EDITION, MAPS, approved, edition_inputs, load_atlas, player_export, read

SPEC = read(MAPS / "cartography/design-system.json")
THEMES = SPEC["themes"]
OUTPUT = MAPS / "generated/cartography/v1.0"
POLITICAL = {"territory", "administrative"}
POINT_PRIORITY = {"capital": 90, "city": 78, "gateway": 75, "settlement": 65, "property": 62,
                  "realm": 82, "celestial": 76, "mountain": 40, "unresolved": 72}


def default_theme(meta):
    mid = meta["id"]
    if mid == "vellorin" or mid == "tiravel":
        return SPEC["defaultTheme"]
    if mid.startswith("worldroot"):
        return "primordial"
    if mid in {"eternal-barrier", "ashvale-grand-arena"}:
        return "engineering"
    if mid in {"celestial-frontier", "dawnforge", "silent-convergence", "astral-archive",
               "crystal-ring-system", "celestial-observatory"}:
        return "eternal"
    if mid in {"holdings", "therons-commercial-estate", "crownway-property", "westwind-coastal-estate",
               "ashvale-lodge", "dragon-friendship-retreat"}:
        return "estate"
    if mid in {"greyhaven-valley", "dsi-academy", "botanical-division"}:
        return "institutional"
    if any(term in mid for term in ("vault", "crypt", "dungeon", "interior")):
        return "dungeon"
    if mid in {"realm-network","aetherion","elaris","verdant-refuge","ivory-expanse","sovereign-frontier",
               "aetherion-grand-transit-city","godforge","veiled-observatory"}:
        return "astral"
    return "settlement"


def resolved_style(feature, theme):
    props = feature["properties"]
    category = props["category"]
    terrain = SPEC["terrain"]
    colors = SPEC["colors"]
    symbol = "engineering" if props.get("engineeringGroup") else SPEC["symbolByFeature"].get(feature["id"],category)
    if symbol not in SPEC["symbols"]:
        symbol = "site"
    fill = {
        "land": theme["paper"], "forest": terrain["forest"], "terrain": terrain["grassland"],
        "elevation": terrain["mountain"], "mountain": terrain["mountain"], "water": terrain["shallows"],
        "river": terrain["river"], "lake": terrain["shallows"], "trail": terrain["road"],
    }.get(category, colors.get(category, theme["ink"]))
    terrain_override = SPEC["terrainByFeature"].get(feature["id"])
    if terrain_override:
        fill = terrain[terrain_override]
    if category in POLITICAL or feature["id"] == "tiravel-island":
        kingdom = "tiravel" if feature["id"] == "tiravel-island" else feature["id"]
        fill = SPEC["kingdoms"].get(kingdom, fill if category == "administrative" else SPEC["kingdoms"]["unassigned"])
    fill = colors.get(props.get("engineeringGroup"), fill)
    stroke = fill if category in {"river", "trail"} else theme["ink"]
    layer = ("symbols" if feature["geometry"]["type"] in {"Point","MultiPoint"} else
             "politics" if category in POLITICAL else "land" if category == "land" else
             "transport" if category == "trail" else "terrain")
    return dict(fill=fill, stroke=stroke, symbol=symbol, layer=layer,
                pattern=terrain_override or category if (terrain_override or category) in SPEC["patterns"] else None,
                opacity=theme["territoryOpacity"] if layer=="politics" else .86,
                line=SPEC["lines"]["proposed"] if props.get("placementStatus")=="proposed" else {"weight":1.1})


def project(meta, xy):
    return (xy[0], meta["bounds"][2] - xy[2]) if meta["projection"] == "xz" else xy[:2]


def label_layout(labels, width, height, *, basic=False):
    """Try placements in screen pixels. Indexing by priority makes ties stable."""
    occupied = []
    result = []
    typography = SPEC["typography"]
    for row in sorted(labels, key=lambda row: (-row["priority"], row["id"])):
        x, y = row["anchor"]
        size = SPEC["typography"]["major" if row["priority"] >= 76 else "regular"]
        words = row["text"].split()
        lines = [" ".join(words)]
        if len(lines[0]) > 22 and len(words) > 1:
            split = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
            lines = [" ".join(words[:split]), " ".join(words[split:])]
        if row.get("water"):
            size -= 1
        metrics = typography["fontMetrics"]["bold" if row["priority"]>=76 else "regular"]
        w = max(sum(metrics.get(c,.72) for c in line) for line in lines) * size * 1.06
        h = len(lines) * (size + 2)
        angle = row.get("angle",0) if len(lines)==1 else 0
        tilt = abs(math.sin(math.radians(angle))) * w
        candidates = [(9,-h/2),(-9-w,-h/2),(-w/2,-h-10),(-w/2,10),
                      (13,-h-10),(-13-w,10),(23,12),(-23-w,-h-12)]
        if row.get("regional") or row.get("water"):
            candidates.extend([(33,-h-27),(-33-w,27),(38,32),(-38-w,-h-32),(-w/2,42),(-w/2,-h-42)])
        for dx, dy in candidates[:1] if basic else candidates:
            box = (x+dx-3, y+dy-2-tilt, x+dx+w+3, y+dy+h+2+tilt)
            if not basic and (box[0]<3 or box[1]<3 or box[2]>width-3 or box[3]>height-3 or
                any(box[0]<b[2] and b[0]<box[2] and box[1]<b[3] and b[1]<box[3] for b in occupied)):
                continue
            occupied.append(box)
            result.append({**row,"box":box,"x":x+dx,"y":y+dy+size,"size":size,"lines":lines,
                           "leader": not angle and (abs(dx)>20 or abs(dy)>22),"angle":angle})
            break
    return result


def scene(data, mid, theme_id=None, width=1024, crop=None, *, basic=False, categories=None, selected=None, label_ids=None):
    meta = data["maps"][mid]
    theme_id = theme_id or default_theme(meta)
    theme = THEMES[theme_id]
    dimensions = meta["bounds"]
    viewport = crop or [0,0,dimensions[0],dimensions[2 if meta["projection"]=="xz" else 1]]
    x0,y0,w,h = viewport
    factor = width/w
    height = round(h*factor)
    features = []
    candidates = []
    checkpoint = (data["checkpoint"] or {}).get("featureId")
    detail = "regional" if mid!="vellorin" or w<dimensions[0]*SPEC["zoom"]["worldFrameFraction"] else "world"
    for item in sorted(data["features"].values(), key=lambda item:item["id"]):
        props = item["properties"]
        geometry = item["geometry"]
        if props["mapId"]!=mid or not geometry or (categories and props["category"] not in categories):
            continue
        style = resolved_style(item, theme)
        features.append({"id":item["id"],"geometry":geometry,"style":style,
                         "status":props["placementStatus"],"discovery":props["discoveryStatus"]})
        if props.get("engineeringGroup") or (label_ids is not None and item["id"] not in label_ids):
            continue
        category = props["category"]
        angle = 0
        if geometry["type"]=="Point":
            anchor = geometry["coordinates"]
        elif category=="river" and geometry["type"]=="LineString" and theme_id=="natural" and width>=700:
            points = geometry["coordinates"]
            a,anchor,b = points[max(0,len(points)//2-1)],points[len(points)//2],points[min(len(points)-1,len(points)//2+1)]
            left,right = sorted((project(meta,a),project(meta,b)))
            angle = max(-24,min(24,math.degrees(math.atan2(right[1]-left[1],right[0]-left[0]))))
        elif category=="territory" and geometry["type"]=="Polygon" and theme_id=="sovereign" and detail=="world":
            points = geometry["coordinates"][0][:-1]
            anchor = [sum(p[i] for p in points)/len(points) for i in (0,1)]
        else:
            continue
        x,y = project(meta,anchor)
        if not (x0<=x<=x0+w and y0<=y<=y0+h):
            continue
        priority = POINT_PRIORITY.get(category,80 if category=="territory" else 70 if category=="river" else 50)
        if item["id"] in {checkpoint,selected}:
            priority += 100
        if detail=="world" and width<SPEC["zoom"]["compactWidth"] and priority<SPEC["zoom"]["compactPriority"]:
            continue
        candidates.append({"id":item["id"],"anchor":[(x-x0)*factor,(y-y0)*factor],"text":props["name"],
                           "priority":priority,"regional":detail=="regional","angle":angle,"water":category=="river"})
    routes = [r for r in data["routes"].values() if r["mapId"]==mid and r["geometry"] and
              (not categories or "trail" in categories)]
    connections = []
    for row in [*data["gateways"].values(),*data.get("relationships",[])]:
        endpoints = [data["features"].get(row[key]) for key in ("origin","destination")]
        if all(f and f["properties"]["mapId"]==mid and (f["geometry"] or {}).get("type")=="Point" for f in endpoints):
            connections.append({**row,"points":[f["geometry"]["coordinates"] for f in endpoints]})
    return dict(version=SPEC["version"],revision=data["revision"],mapId=mid,theme=theme_id,
                viewport=viewport,width=width,height=height,detail=detail,layers=SPEC["layers"],
                features=features,routes=routes,connections=connections,checkpoint=checkpoint,
                labels=label_layout(candidates,width,height,basic=basic),labelCandidates=candidates,
                completeness=meta.get("completenessStatus"))


def atlas():
    catalog, proposal = edition_inputs(ACTIVE_EDITION)
    data = load_atlas(edition=ACTIVE_EDITION)
    if data["revision"]!=SPEC["geographyRevision"] or set(approved(catalog,proposal))!=set(data["groups"]):
        raise ValueError("Cartography requires the approved geography revision")
    return player_export(data)


def svg(data, plate):
    from collections import defaultdict
    mid, theme_id = plate["mapId"], plate["theme"]
    meta, theme = data["maps"][mid], THEMES[theme_id]
    width, height = plate["width"], plate["height"]
    x0,y0,w,_ = plate["viewport"]
    factor = width/w
    paper, ink = theme["paper"], theme["ink"]
    font = SPEC["typography"]
    layers = defaultdict(list)

    def xy(coordinates):
        x,y = project(meta,coordinates)
        return (x-x0)*factor,(y-y0)*factor

    def path(points, close=False):
        if not points:
            return ""
        return "M" + " L".join(f"{x:.2f} {y:.2f}" for x,y in map(xy,points)) + (" Z" if close else "")

    def line_attrs(style):
        return f'stroke-width="{style["weight"]}" stroke-dasharray="{style.get("dash","none")}"'

    defs = "".join(f'<pattern id="texture-{key}" width="28" height="24" patternUnits="userSpaceOnUse">'
                   f'<path d="{shape}" fill="none" stroke="{ink}" opacity=".34"/></pattern>'
                   for key,shape in SPEC["patterns"].items())
    defs += "".join(f'<path id="sym-{key}" d="{shape}"/>' for key,shape in SPEC["symbols"].items())
    defs += '<clipPath id="map-clip"><rect width="%s" height="%s"/></clipPath>' % (width,height)

    for row in plate["features"]:
        ident, g, style = row["id"], row["geometry"], row["style"]
        p = data["features"][ident]["properties"]
        category = p["category"]
        kind, coords = g["type"], g["coordinates"]
        target = layers[style["layer"]]
        if kind in {"Point","MultiPoint"}:
            markers = coords if kind=="MultiPoint" else [coords]
            for index, marker in enumerate(markers):
                x,y = xy(marker)
                checkpoint = ident==plate["checkpoint"]
                symbol = "checkpoint" if checkpoint else style["symbol"]
                scale = 1.18 if plate["detail"]=="regional" else .82
                fill = SPEC["colors"]["checkpoint"] if checkpoint else style["fill"]
                target = layers["checkpoint"] if checkpoint else layers["symbols"]
                target.append(f'<g id="feature-{ident}-{index}" transform="translate({x:.2f} {y:.2f}) scale({scale})">'
                              f'<title>{escape(p["name"])}</title><use href="#sym-{symbol}" xlink:href="#sym-{symbol}" fill="{fill}" stroke="{ink}" stroke-width=".9"/>'
                              + (f'<path d="M-3 3 H3 M0 -2 V3" fill="none" stroke="{paper}" stroke-width="1"/>' if plate["detail"]=="regional" and symbol in {"capital","city","settlement","property"} else "") + '</g>')
            continue
        polygon = kind in {"Polygon","MultiPolygon"}
        if kind=="Polygon":
            groups = coords
        elif kind=="MultiPolygon":
            groups = [ring for poly in coords for ring in poly]
        elif kind=="MultiLineString":
            groups = coords
        elif kind=="LineString":
            groups = [coords]
        else:
            continue
        d = " ".join(path(group,polygon) for group in groups)
        fill = style["fill"] if polygon else "none"
        target.append(f'<path id="feature-{ident}" d="{d}" fill="{fill}" fill-rule="evenodd" '
                      f'fill-opacity="{style["opacity"]}" stroke="{style["stroke"]}" {line_attrs(style["line"])}>'
                      f'<title>{escape(p["name"])}</title></path>')
        if polygon and style["pattern"]:
            target.append(f'<path d="{d}" fill="url(#texture-{style["pattern"]})" fill-rule="evenodd"/>')

    for route in plate["routes"]:
        status = route["status"]
        style = SPEC["lines"].get(status,SPEC["lines"]["proposed"])
        weight = style["weight"] * (1.65 if theme["transportEmphasis"] else 1)
        layers["transport"].append(f'<path id="{route["id"]}" d="{path(route["geometry"]["coordinates"])}" fill="none" '
            f'stroke="{SPEC["terrain"]["road"]}" {line_attrs({**style,"weight":weight})}><title>{escape(status)} access</title></path>')
    for connection in plate["connections"]:
        summary = connection.get("qualifier") or " · ".join(connection.get("requirements",[]))
        line = SPEC["lines"]["restricted" if connection["status"]=="restricted" else "historical"]
        layers["connections"].append(f'<path d="{path(connection["points"])}" fill="none" stroke="{SPEC["colors"]["gateway"]}" '
            f'{line_attrs(line)}><title>{escape(summary)}</title></path>')

    for label in plate["labels"]:
        x,y = label["x"],label["y"]
        if label["leader"]:
            ax,ay = label["anchor"]
            layers["labels"].append(f'<path d="M{ax:.2f} {ay:.2f} L{x:.2f} {y-4:.2f}" stroke="{ink}" opacity=".48"/>')
        tspans = "".join(f'<tspan x="{x:.2f}" dy="{0 if i==0 else label["size"]+2}">{escape(text)}</tspan>'
                         for i,text in enumerate(label["lines"]))
        common = (f'x="{x:.2f}" y="{y:.2f}" font-size="{label["size"]}" '
                  f'font-weight="{700 if label["priority"]>=76 else 500}"')
        if label["angle"]:
            common += f' transform="rotate({label["angle"]:.2f} {x:.2f} {y:.2f})"'
        # PNG uses Cairo, which paints SVG text strokes after fills regardless of paint-order.
        layers["labels"].append(f'<text {common} aria-hidden="true" fill="{paper}" stroke="{paper}" '
                               f'stroke-width="{font["halo"]}" stroke-linejoin="round">{tspans}</text>')
        layers["labels"].append(f'<text data-label="{label["id"]}" {common} fill="{ink}">{tspans}</text>')

    content = "".join(f'<g id="{layer}">{"".join(layers[layer])}</g>' for layer in SPEC["layers"])
    scale = meta.get("scale")
    footer = f'{plate["completeness"] or "Coverage varies"} · {plate["revision"][:12]}'
    furniture = ""
    if scale:
        units = w * .16
        magnitude = 10 ** math.floor(math.log10(units * scale["metersPerUnit"]))
        meters = math.floor(units * scale["metersPerUnit"] / magnitude) * magnitude
        length = meters / scale["metersPerUnit"] * factor
        readout = f"{meters/1000:g} km" if meters>=1000 else f"{meters:g} m"
        furniture = f'<path d="M16 {height+25} h{length:.2f}" stroke="{ink}" stroke-width="2"/><text x="16" y="{height+20}" font-size="12">{readout}</text>'
        furniture += f'<path d="M{width-19} 20 l-5 12 h10 Z" fill="{ink}"/><text x="{width-23}" y="17" font-size="11">N</text>'
    else:
        footer += " · Uncalibrated"
    legend = "Dashed roads · access unverified" if plate["routes"] else "Gold star · closing location" if any(r["id"]==plate["checkpoint"] for r in plate["features"]) else ""
    if plate["completeness"]=="unplaced":
        content += f'<text x="{width/2}" y="{height/2}" text-anchor="middle" font-size="15">Internal placements remain unknown</text>'
    title = (plate.get("title") or meta["name"]) + " · " + theme["name"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{width}" height="{height+96}" viewBox="0 0 {width} {height+96}" role="img">'
            f'<title>{escape(title)}</title><defs>{defs}</defs>'
            f'<rect width="100%" height="100%" fill="{paper}"/><g fill="{ink}" font-family="{font["serif"]}">'
            f'<text x="16" y="23" font-size="{17 if width<500 else 22}" font-weight="700">{escape(plate.get("title") or meta["name"])}</text>'
            f'<text x="16" y="41" font-size="12" font-family="{font["sans"]}">{escape(theme["name"])}</text>'
            f'<g transform="translate(0 49)"><rect width="{width}" height="{height}" fill="{theme["water"]}"/>'
            f'<g clip-path="url(#map-clip)">{content}{furniture if not scale else ""}</g>{furniture if scale else ""}'
            f'<text x="16" y="{height+42}" font-family="{font["sans"]}" font-size="10">{legend}</text>'
            f'<text x="{width-12}" y="{height+36}" text-anchor="end" font-family="{font["sans"]}" font-size="11">{escape(footer)}</text>'
            '</g></g></svg>\n')

def chat_presentation(data, ident, theme_id=None, width=1024):
    inset = ident=="ashvale-inset"
    mid = "vellorin" if inset else ident
    plate = scene(data,mid,theme_id,width,SPEC["crop"] if inset else None)
    theme_id = plate["theme"]
    path = f"{theme_id}/{ident}"
    available = (OUTPUT / f"{path}.svg").is_file()
    return {
        "version":SPEC["version"],"geographyRevision":plate["revision"],"mapId":mid,
        "theme":theme_id,"palette":{"theme":THEMES[theme_id],"terrain":SPEC["terrain"],"kingdoms":SPEC["kingdoms"]},
        "symbolDefinitions":{key:SPEC["symbols"][key] for key in sorted({row["style"]["symbol"] for row in plate["features"]}|{"checkpoint"})},
        "featureStyles":{row["id"]:row["style"] for row in plate["features"]},
        "typography":SPEC["typography"],"layers":SPEC["layers"],"lines":SPEC["lines"],
        "detail":plate["detail"],"viewport":plate["viewport"],"width":plate["width"],"height":plate["height"],
        "labels":plate["labels"],"completeness":plate["completeness"],
        "assets":{ext:f"maps/generated/cartography/v1.0/{path}.{ext}" for ext in ("svg","png")} if available else {},
    }
