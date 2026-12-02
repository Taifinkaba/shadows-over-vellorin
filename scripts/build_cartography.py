"""Build the separate Worldforge v1.0 presentation edition and review assets."""
import argparse
from html import escape
import json
import re
import xml.etree.ElementTree as ET

from cairosvg import svg2png
from cartography import MAPS, OUTPUT, SPEC, THEMES, atlas, scene, svg


def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def save(stem, body, width=None):
    target = OUTPUT / stem
    target.parent.mkdir(parents=True, exist_ok=True)
    target.with_suffix(".svg").write_text(body)
    svg2png(bytestring=body.encode(), write_to=str(target.with_suffix(".png")), output_width=width)


def sheet(title, tiles, columns=3, cell=(340,100)):
    width, height = columns*cell[0], 50+((len(tiles)+columns-1)//columns)*cell[1]
    body = []
    for i,tile in enumerate(tiles):
        x,y = i%columns*cell[0],50+i//columns*cell[1]
        body.append(f'<g transform="translate({x} {y})">{tile}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            '<rect width="100%" height="100%" fill="#EADBC8"/>'
            f'<g fill="#2C221E" font-family="DejaVu Serif"><text x="18" y="32" font-size="24">{escape(title)}</text>'
            + "".join(body) + "</g></svg>\n")


def map_tile(body,prefix,w=600,h=495):
    root = ET.fromstring(body)
    width, height = root.get("viewBox").split()[2:]
    body = re.sub(r'id="([^"]+)"',lambda m:f'id="{prefix}{m[1]}"',body)
    body = re.sub(r'(href="#|url\(#)([^"\)]+)',lambda m:f'{m[1]}{prefix}{m[2]}',body)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid meet">'
            + body[body.index(">")+1:body.rindex("</svg>")] + "</svg>")


def comparison(title, maps, columns=2):
    body = sheet(title,[map_tile(item,f"tile-{i}-") for i,item in enumerate(maps)],columns,(600,495))
    return body.replace('xmlns="http://www.w3.org/2000/svg"', 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"',1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maps-only",action="store_true")
    args=parser.parse_args()
    data=atlas()
    assets=[]
    capture={}
    presentations=[
        ("royal/vellorin","vellorin","royal",None,None),
        ("sovereign/vellorin","vellorin","sovereign",None,None),
        ("expedition/vellorin","vellorin","expedition",None,None),
        ("natural/vellorin","vellorin","natural",None,None),
        ("royal/ashvale-inset","vellorin","royal",SPEC["crop"],None),
        ("estate/estate-ownership","therons-commercial-estate","estate",None,{"owned","expansion","property"}),
        ("estate/evergreen-trail","therons-commercial-estate","estate",None,{"owned","terrain","trail","property","river"}),
    ]
    from cartography import default_theme
    presentations += [(f'{default_theme(meta)}/{mid}',mid,None,None,None)
                      for mid,meta in data["maps"].items() if mid!="vellorin"]
    for stem,mid,theme,crop,categories in presentations:
        plate=scene(data,mid,theme,1024,crop,categories=categories)
        if crop:
            plate["title"]="Ashvale regional inset"
        body=svg(data,plate)
        save(stem,body)
        capture[stem]=body
        assets.append(dict(mapId=mid,theme=plate["theme"],version=SPEC["version"],revision=data["revision"],
            completeness=plate["completeness"],width=plate["width"],height=plate["height"]+96,
            svg=f"{stem}.svg",png=f"{stem}.png"))
    json_write(OUTPUT/"asset-index.json",assets)
    if args.maps_only:
        return

    ref={
        "symbols":[f'<path d="{d}" transform="translate(34 37) scale(2.5)" fill="#C79550" stroke="#2C221E"/><text x="64" y="42">{escape(name)}</text>' for name,d in SPEC["symbols"].items()],
        "kingdoms":[f'<rect x="18" y="12" width="58" height="38" fill="{v}"/><text x="86" y="36">{k} {v}</text>' for k,v in SPEC["kingdoms"].items()],
        "terrain-palette":[f'<rect x="18" y="12" width="58" height="38" fill="{v}"/><text x="86" y="36">{k} {v}</text>' for k,v in SPEC["terrain"].items()],
        "line-hierarchy":[f'<path d="M20 45 H200" stroke="#8C3B2B" stroke-width="{v["weight"]}" stroke-dasharray="{v.get("dash","none")}"/><text x="20" y="28">{k}</text>' for k,v in SPEC["lines"].items()],
        "layer-order":[f'<text x="18" y="35">{i+1}. {k}</text>' for i,k in enumerate(SPEC["layers"])],
        "typography":[f'<text x="18" y="42" font-size="{size}">{text}</text>' for text,size in [("Vellorin",26),("Caelthorne",15),("Ashvale Estate",13),("Approved geometry",11)]],
        "symbol-scales":[f'<path d="{d}" transform="translate(30 40)" fill="#C79550"/><g transform="translate(95 40) scale(2.4)"><path d="{d}" fill="#C79550"/><path d="M-3 3 H3 M0 -2 V3" stroke="#F0E5D0" fill="none"/></g><text x="124" y="44">{escape(name)}</text>' for name,d in SPEC["symbols"].items()],
        "terrain-illustrations":[
            f'<path d="{d}" transform="translate(24 8) scale(2.5)" stroke="#2C221E" fill="none"/><text x="108" y="45">{escape(name)}</text>'
            for name,d in SPEC["patterns"].items()],
    }
    for name,tiles in ref.items():
        save(f"reference/{name}",sheet(name.replace("-"," ").title(),tiles))
    save("previews/theme-comparison",comparison("Mortal atlas themes",[capture[f"{k}/vellorin"] for k in ("royal","sovereign","expedition","natural")]))
    for name,new_path,old in [
        ("royal","royal/vellorin","vellorin"),("estate","estate/therons-commercial-estate","therons-commercial-estate"),
        ("worldroot","primordial/worldroot","worldroot"),("realms","astral/realm-network","realm-network"),
        ("celestial","eternal/celestial-frontier","celestial-frontier"),("barrier","engineering/eternal-barrier","eternal-barrier")]:
        old_svg=(MAPS/"generated/v2.1/approved"/f"{old}.svg").read_text()
        save(f"previews/previous-{name}",comparison("Approved V2.1 and Living Atlas",[old_svg,capture[new_path]]))
    basic=scene(data,"vellorin","royal",1024,SPEC["crop"],basic=True)
    save("previews/typography",comparison("Legacy and revised label typography",[(MAPS/"generated/v2.1/approved/vellorin.svg").read_text(),capture["royal/vellorin"]]))
    save("previews/label-placement",comparison("Fixed anchors and collision-aware labels",[svg(data,basic),capture["royal/ashvale-inset"]]))
    for width in (360,600,1024,1920):
        for name,mid,crop in [("royal","vellorin",None),("ashvale","vellorin",SPEC["crop"]),
            ("estate","therons-commercial-estate",None),("dsi-academy","dsi-academy",None),
            ("worldroot","worldroot",None),("eternal-barrier","eternal-barrier",None)]:
            save(f"previews/{width}/{name}",svg(data,scene(data,mid,width=width,crop=crop)))


if __name__=="__main__":
    main()
