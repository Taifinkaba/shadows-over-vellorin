"""Render deterministic Worldforge SVG plates and optional PNG previews."""
import argparse
from collections import defaultdict
from html import escape

if __package__:
    from .worldforge import ACTIVE_EDITION, EDITIONS, MAPS, approved, edition_inputs, load_atlas, player_export, read
else:
    from worldforge import ACTIVE_EDITION, EDITIONS, MAPS, approved, edition_inputs, load_atlas, player_export, read

LAYERS=("water","landmasses","terrain","elevation","forests","rivers-and-lakes","political-territories","borders",
        "roads-and-trails","maritime-routes","air-corridors","settlements","properties","arcane-sites",
        "dimensional-gateways","labels","current-location","exploration-status","decorative-elements","legend","scale-bar","compass")
MARKER_LAYERS={"city":"settlements","settlement":"settlements","capital":"settlements","property":"properties",
               "gateway":"dimensional-gateways","arcane":"arcane-sites","land":"landmasses","territory":"political-territories",
               "river":"rivers-and-lakes","water":"rivers-and-lakes","forest":"forests","elevation":"elevation",
               "terrain":"terrain","trail":"roads-and-trails","unresolved":"exploration-status"}
PALETTE={
    "land":("#e6d0a1","#695234"),"territory":("#c4875b","#854332"),
    "forest":("#839363","#4e5d3c"),"terrain":("#d8cb88","#7d754c"),
    "elevation":("#a59b8a","#5e594d"),"river":("none","#4d8197"),
    "water":("#729bab","#456b84"),"trail":("none","#873a33"),
}
KINGDOMS=["#c99160","#cf9a70","#a6a671","#caac62","#a2aabb","#ae9cc3"]


def number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def project(point,meta):
    if meta["projection"]=="xz":
        return [point[0],meta["bounds"][2]-point[2]]
    return point[:2]


def render(data,map_id,style="illustrated",prefix=""):
    meta=data["maps"][map_id]
    width,height=meta["bounds"][0],meta["bounds"][-1 if meta["projection"]=="xz" else 1]
    space=map_id in {"celestial-frontier","realm-network","worldroot","worldroot-vertical"}
    dark=space and style=="illustrated"
    v21=data["proposalId"]==ACTIVE_EDITION
    v2=v21 or data["proposalId"].endswith("-v2")
    ink="#f4e4ba" if dark else "#332820"
    paper="#151e34" if dark else "#f7edda"
    frame="#b89252" if dark else "#947039"
    layers=defaultdict(list)
    labels=[]
    def coord(p):
        return " ".join(number(v) for v in project(p,meta))
    def append(layer,s):
        layers[layer].append(s)
    def paint(ident,g,category,status,label):
        kind=g["type"]; coordinates=g["coordinates"]
        fill,stroke=PALETTE.get(category,("#7a492c",ink))
        if v2:
            colors={"owned":("#88a56e","#466238"),"expansion":("#edd2ab","#996137"),
                    "administrative":("#8fafac","#315e68"),"unresolved":("#d6cbbb","#736456")}
            fill,stroke=colors.get(category,(fill,stroke))
            engineering=data["features"][ident]["properties"].get("engineeringGroup")
            if engineering:
                fill={"phase-vi-test":"#a4719d","combat-obelisk":"#973842","spectator-protection":"#3e8196",
                      "stabilization":"#5c8350","combat-containment":"#ce783e","primary":"#c37a1b",
                      "secondary":"#5964a6","outer":"#39867e"}[engineering]
        if category=="territory":
            fill=KINGDOMS[sum(map(ord,ident))%len(KINGDOMS)]
        size=max(2,width/215)
        dashed=' stroke-dasharray="5 4"' if status=="proposed" and kind!="Point" else ""
        attr=f'id="{prefix}f-{ident}" fill="{fill}" stroke="{stroke}" stroke-width="{number(size/2)}"{dashed}'
        group=MARKER_LAYERS.get(category,"arcane-sites")
        if v2:
            group={"owned":"landmasses","expansion":"landmasses","administrative":"borders"}.get(category,group)
            if category=="unresolved" and "Polygon" in kind:
                group="political-territories"
        if kind in {"Point","MultiPoint"}:
            points=[coordinates] if kind=="Point" else coordinates
            body=[]
            for p in points:
                x,y=project(p,meta)
                if category in {"elevation","mountain"}:
                    body.append(f'<path d="M {number(x-size*2)} {number(y+size)} L {number(x)} {number(y-size*2)} L {number(x+size*2)} {number(y+size)} Z"/>')
                else:
                    radius=size*1.3 if kind=="Point" else size*.55
                    body.append(f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(radius)}"/>')
            append(group,f'<g {attr} data-placement="{status}"><title>{escape(label)}</title>{"".join(body)}</g>')
            if kind=="Point":
                x,y=project(coordinates,meta)
                labels.append((x,y,label,ident))
        elif "Polygon" in kind:
            polys=[coordinates] if kind=="Polygon" else coordinates
            path=" ".join("M "+" L ".join(coord(p) for p in ring)+" Z" for poly in polys for ring in poly)
            opacity=.72 if category=="territory" else .96
            if v2:
                opacity={"administrative":.36,"unresolved":.33}.get(category,opacity)
            append(group,f'<path {attr} fill-rule="evenodd" opacity="{opacity}" d="{path}"><title>{escape(label)}</title></path>')
            if category=="territory" or v2 and category in {"owned","expansion","administrative","unresolved"}:
                ring=polys[0][0][:-1]
                avg=[sum(p[axis] for p in ring)/len(ring) for axis in range(len(ring[0]))]
                labels.append((*project(avg,meta),label,ident))
        else:
            lines=[coordinates] if kind=="LineString" else coordinates
            path=" ".join("M "+" L ".join(coord(p) for p in part) for part in lines)
            append(group,f'<path {attr} d="{path}"><title>{escape(label)}</title></path>')

    subsets={
        "physical":{"land","water","river","elevation","forest","terrain","mountain","lake","site","forest"},
        "political":{"land","territory","capital","city","settlement"},
        "transport":{"land","water","river","capital","city","settlement","property"},
        "technical":None,"illustrated":None,"discovery":None,
    }
    focus=subsets[style]
    if v2 and style=="political":
        focus=focus|{"administrative","unresolved"}
    for ident,f in sorted(data["features"].items()):
        p=f["properties"]
        if f["geometry"] and p["mapId"]==map_id and (focus is None or p["category"] in focus):
            paint(ident,f["geometry"],p["category"],p["placementStatus"],p["name"])
    if style in {"illustrated","technical","transport"}:
        for ident,r in sorted(data["routes"].items()):
            if r["mapId"]==map_id and r["geometry"]:
                route_type=(r["routeType"] or "").casefold()
                target="air-corridors" if "air" in route_type else "maritime-routes" if "water" in route_type else "roads-and-trails"
                path="M "+" L ".join(coord(p) for p in r["geometry"]["coordinates"])
                dashed=' stroke-dasharray="5 4"' if r["status"]!="verified" else ""
                append(target,f'<path id="{prefix}route-{ident}" d="{path}" fill="none" stroke="#8c473a" stroke-width="2.2"{dashed}><title>{escape(ident)}</title></path>')
    if map_id=="realm-network":
        for ident,g in sorted(data["gateways"].items()):
            a,b=(data["features"].get(g[k],{}).get("geometry") for k in ("origin","destination"))
            if a and b:
                dash="" if g["bidirectional"] else ' stroke-dasharray="4 7"'
                append("dimensional-gateways",f'<path id="{prefix}gateway-{ident}" d="M {coord(a["coordinates"])} L {coord(b["coordinates"])}" stroke="#64b8b6" stroke-width="4"{dash}><title>{escape(g["requirements"][0])}</title></path>')
    if v2:
        for row in data.get("relationships",[]):
            a,b=(data["features"].get(row[key]) for key in ("origin","destination"))
            if all(f and f["geometry"] and f["geometry"]["type"]=="Point" and f["properties"]["mapId"]==map_id for f in (a,b)):
                color="#b15453" if row["status"]=="restricted" else "#ac8b59"
                path=" L ".join(coord(f["geometry"]["coordinates"]) for f in (a,b))
                append("dimensional-gateways",f'<path id="{prefix}relationship-{row["id"]}" d="M {path}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="4 5"><title>{escape(row["qualifier"])}</title></path>')
    positions=[]
    font=max(10,width/90)
    for x,y,text,ident in labels:
        span=len(text)*font*.54
        for dx,dy in [(9,-9),(8,font+5),(-span-9,-8),(-span-9,font+5),(8,-24),(-span-9,-24)]:
            u,v=x+dx,y+dy
            box=(u,v-font,u+span,v+3)
            if 0<=u and box[2]<width and 0<=box[1] and v<height and not any(
                box[0]<b[2] and box[2]>b[0] and box[1]<b[3] and box[3]>b[1] for b in positions):
                positions.append(box)
                position=f'x="{number(u)}" y="{number(v)}" font-size="{number(font)}"'
                title=escape(text)
                append("labels",f'<text {position} stroke="{paper}" stroke-width="2.5" fill="{paper}" aria-hidden="true">{title}</text>'
                    f'<text id="{prefix}label-{ident}" {position} fill="{ink}">{title}</text>')
                break
    checkpoint=data["checkpoint"]
    if checkpoint and (current:=data["features"].get(checkpoint["featureId"])) and current["geometry"] and current["properties"]["mapId"]==map_id:
        x,y=project(current["geometry"]["coordinates"],meta)
        append("current-location",f'<path id="{prefix}checkpoint" transform="translate({x} {y})" d="M 0 -14 L 4 -4 L 14 -4 L 6 2 L 9 13 L 0 6 L -9 13 L -6 2 L -14 -4 L -4 -4 Z" fill="#e9aa33" stroke="#614324"><title>Closing checkpoint</title></path>')
    if not any(f["geometry"] and f["properties"]["mapId"]==map_id for f in data["features"].values()):
        append("exploration-status",f'<text x="{width/2}" y="{height/2}" text-anchor="middle" fill="{ink}" font-size="20">No sourced site plan · unplaced</text>')
    if v21 and style=="discovery":
        for ident,f in data["features"].items():
            p=f["properties"]
            if p["mapId"]==map_id and f["geometry"] and f["geometry"]["type"]=="Point":
                visited=p.get("visitStatus") in {"historically-visited","currently-occupied"}
                known=p["discoveryStatus"] in {"discovered","historically-known","partially-explored"}
                x,y=project(f["geometry"]["coordinates"],meta)
                stroke="#3b754d" if visited else "#60749a" if known else "#a37335"
                layers["exploration-status"].append(f'<circle id="{prefix}discovery-{ident}" cx="{x}" cy="{y}" r="8" fill="none" stroke="{stroke}"/>')
    if style=="discovery":
        append("exploration-status",f'<text x="15" y="{height-15}" fill="{ink}" font-size="14">Recorded locations do not establish survey coverage or player discovery.</text>')
    scale=meta["scale"]
    if scale:
        units=width/8
        append("scale-bar",f'<path d="M 25 {height-26} h {number(units)}" stroke="{ink}" stroke-width="3"/><text x="25" y="{height-34}" font-size="12" fill="{ink}">{number(units*scale["metersPerUnit"]/1000)} km · {scale["status"]}</text>')
    if meta["coordinateSystem"]=="cartesian":
        append("compass",f'<text x="{width-22}" y="32" font-size="16" fill="{ink}">N</text><path d="M {width-17} 38 l -6 12 h 12 Z" fill="{frame}"/>')
    effective=v21 and not data["draft"]
    legend=read(MAPS/"legend.json")
    if width>=650:
        heading="Draft geometry · dashed     |     Gold star · closing location"
        if effective:
            heading="Dashed roads · access unverified  |  Gold star · closing location"
        if v2 and map_id=="ashvale-grand-arena":
            heading="Test / combat obelisks · spectator / stability / containment"
        if v2 and map_id=="eternal-barrier":
            heading="Gold primary · indigo secondary · teal outer"
        if v2 and map_id=="therons-commercial-estate":
            heading="Green owned parcel · orange proposed expansion"
        append("legend",f'<g><title>{escape(heading if effective else legend["proposed"])}</title><rect x="{width-350}" y="{height-49}" width="328" height="29" rx="4" fill="{paper}" stroke="{frame}"/><text x="{width-342}" y="{height-31}" font-size="11" fill="{ink}">{heading}</text></g>')
    content="".join(f'<g id="{prefix}{layer}">{"".join(layers[layer])}</g>' for layer in LAYERS)
    bar=52
    notice="DRAFT · proposed placements and scales" if data["draft"] else "APPROVED AND HISTORICAL DATA"
    text_size=max(13,width/54)
    title=f"{meta['name']}  /  {style.title()}"
    if v2:
        title=f"{meta['name']}  /  {'V2.1' if v21 else 'V2'} {style.title()}"
    if effective:
        title=f"{meta['name']} / V2.1 Approved {style.title()}"
    background="#a8c4c7" if map_id=="vellorin" or v2 and map_id=="tiravel" else paper
    texture=(f'<defs><pattern id="{prefix}paper-lines" width="7" height="7" patternUnits="userSpaceOnUse">'
        f'<path d="M 0 7 L 7 0" stroke="{frame}" stroke-width=".3" opacity=".27"/></pattern></defs>')
    if v21:
        notice=(f"{meta['completenessStatus'].title()} · {meta['geographyApprovalStatus']} · "
                f"{data['revision'][:12]}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height+2*bar}" font-family="Georgia,serif" role="img">'
            f'<title>{escape(title)}</title>{texture}<rect width="{width}" height="{height+2*bar}" fill="{paper}"/>'
            f'<rect x="0" y="{bar}" width="{width}" height="{height}" fill="{background}"/>'
            f'<rect x="0" y="{bar}" width="{width}" height="{height}" fill="url(#{prefix}paper-lines)"/>'
            f'<g transform="translate(0 {bar})">{content}</g>'
            f'<rect x="5" y="5" width="{width-10}" height="{height+2*bar-10}" fill="none" stroke="{frame}" stroke-width="3"/>'
            f'<text x="19" y="34" fill="{ink}" font-size="{number(text_size)}" font-weight="700">{escape(title)}</text>'
            f'<text x="19" y="{height+78}" fill="{ink}" font-size="{number(max(10,width/94))}">{notice} · Year 860</text>'
            '</svg>\n')


def suite(edition="year860-worldforge-v1", *, effective=False):
    data=player_export(load_atlas(not effective,edition=edition))
    result={mid:render(data,mid) for mid in data["maps"]}
    result.update({f"vellorin-{style}":render(data,"vellorin",style)
                   for style in ("physical","political","transport","discovery","technical")})
    for i,mid in enumerate(("vellorin","therons-commercial-estate","realm-network","celestial-frontier"),1):
        result[f"worldforge-sheet-{i}"]=result[mid]
    if not edition.endswith("-v1"):
        def focused(name,frame,categories):
            view={**data,"features":{key:f for key,f in data["features"].items()
                  if f["properties"]["category"] in categories}}
            result[name]=render(view,frame)
        focused("vellorin-watersheds","vellorin",{"land","water","river","elevation","forest","terrain","mountain"})
        focused("vellorin-elevation","vellorin",{"land","elevation","mountain"})
        focused("vellorin-historical-sites","vellorin",{"land","site","ruin","unresolved"})
        focused("estate-ownership","therons-commercial-estate",{"owned","expansion","property"})
        focused("estate-expansion-overlay","therons-commercial-estate",{"owned","expansion"})
        focused("evergreen-trail","therons-commercial-estate",{"owned","terrain","trail","property"})
        focused("worldroot-floating-regions","worldroot",{"terrain","realm"})
        result["worldroot-technical"]=render(data,"worldroot","technical")
    if not edition.endswith("-v1") and not effective:
        comparison=player_export(load_atlas(True))
        for name,frame in [("vellorin","vellorin"),("estate","therons-commercial-estate"),
                           ("worldroot","worldroot-vertical"),("barrier","celestial-frontier")]:
            left=render(comparison,frame,prefix="before-").replace(
                '<svg xmlns=', '<svg x="0" y="48" width="760" height="570" xmlns=',1)
            right=render(data,frame,prefix="after-").replace(
                '<svg xmlns=', '<svg x="760" y="48" width="760" height="570" xmlns=',1)
            result[f"compare-{name}"]=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 625">'
                f'<rect width="1520" height="625" fill="#f6ebd4"/><text x="20" y="30" font-family="Georgia" font-size="25">'
                f'Worldforge V1  /  V2 draft comparison</text>{left.strip()}{right.strip()}</svg>\n')
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--png",action="store_true")
    parser.add_argument("--edition",choices=EDITIONS,default=ACTIVE_EDITION)
    args=parser.parse_args()
    destination=MAPS/"generated"
    if not args.edition.endswith("-v1"):
        destination=destination/args.edition.rsplit("-",1)[1]
    effective=args.edition==ACTIVE_EDITION and bool(approved(*edition_inputs(args.edition)))
    if effective:
        destination=destination/"approved"
    destination.mkdir(parents=True,exist_ok=True)
    previews={"vellorin-physical","vellorin-political","vellorin-transport","worldroot","worldroot-vertical",
              "tiravel","ashvale-grand-arena","eternal-barrier","evergreen-trail","compare-vellorin","compare-estate"}
    for name,body in suite(args.edition,effective=effective).items():
        (destination/f"{name}.svg").write_text(body)
        if args.png and (effective or name.startswith("worldforge-sheet") or name in previews):
            from cairosvg import svg2png
            svg2png(bytestring=body.encode(),write_to=str(destination/f"{name}.png"),output_width=1050)
