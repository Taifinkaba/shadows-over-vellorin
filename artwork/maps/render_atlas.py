"""Render the Year 860 atlas plates from the label registry and painted vignettes."""
from pathlib import Path
import json
import math

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
REGISTRY = json.loads((HERE / "year860-expanded-atlas-label-registry.json").read_text())
LABELS = {row["id"]: row for row in REGISTRY["labels"]}
WIDTH, HEIGHT = 1664, 1512
GOLD = "#92713d"


def font(size, style=""):
    return ImageFont.truetype("DejaVuSerif" + style + ".ttf", size)


def symbol(draw, x, y, name, color):
    if name == "current":
        draw.polygon([(x + round((12 if i % 2 == 0 else 5) * math.sin(i * math.pi / 5)),
                       y - round((12 if i % 2 == 0 else 5) * math.cos(i * math.pi / 5)))
                      for i in range(10)], fill=color)
    elif name in {"capital", "city"}:
        draw.rectangle((x-7, y-5, x+7, y+6), outline=color, width=2)
        for dx in (-6, 0, 6):
            draw.line((x+dx, y-9, x+dx, y-4), fill=color, width=2)
        if name == "capital":
            draw.line((x,y-14,x,y-7),fill=color,width=2)
            draw.polygon((x,y-14,x+7,y-12,x,y-10),fill=color)
    elif name == "property":
        draw.polygon((x-9,y-2,x,y-9,x+9,y-2),outline=color,width=2)
        draw.rectangle((x-6,y-2,x+6,y+7),outline=color,width=2)
    elif name == "mountain":
        draw.line((x-10, y+6, x-1, y-8, x+10, y+6), fill=color, width=2)
    elif name == "forest":
        draw.line((x-8, y+4, x, y-8, x+8, y+4, x-8, y+4), fill=color, width=2)
    elif name in {"river", "lake"}:
        draw.arc((x-9, y-5, x+9, y+5), 0, 360 if name == "lake" else 180, fill=color, width=2)
    elif name == "celestial":
        draw.polygon((x,y-9,x+3,y-3,x+9,y,x+3,y+3,x,y+9,x-3,y+3,x-9,y,x-3,y-3),fill=color)
    elif name in {"arcane", "gateway", "realm"}:
        draw.polygon((x,y-8,x+8,y,x,y+8,x-8,y), outline=color, width=2)
        if name == "gateway":
            draw.ellipse((x-3,y-3,x+3,y+3),fill=color)
    elif name == "ruin":
        draw.line((x-7,y+6,x-7,y-6,x+4,y-6,x+4,y+2), fill=color, width=2)
    elif name == "unresolved":
        draw.text((x, y), "?", font=font(19, "-Bold"), fill=color, anchor="mm")
    else:
        draw.ellipse((x-3,y-3,x+3,y+3),fill=color)


def line(draw, start, end, style, color):
    if style == "solid-luminous":
        draw.line((*start, *end), fill="#80acae", width=8)
        draw.line((*start, *end), fill="#f5fff0", width=2)
        return
    if style == "dotted-glowing":
        color = "#467c80"
    draw_x, draw_y = start
    dx, dy = end[0]-draw_x, end[1]-draw_y
    length = math.hypot(dx, dy)
    step, mark = (13, 3) if style == "dotted-glowing" else (18, 8)
    for distance in range(0, int(length), step):
        last = min(distance + mark, length)
        draw.line((draw_x+dx*distance/length, draw_y+dy*distance/length,
                   draw_x+dx*last/length, draw_y+dy*last/length), fill=color, width=3)


class Plate:
    def __init__(self, sheet, art):
        self.sheet = sheet
        self.dark = sheet == "IV"
        self.paper = "#171e33" if self.dark else "#f6ebd4"
        self.ink = "#f6ead3" if self.dark else "#29271e"
        self.muted = "#cdbb9b" if self.dark else "#615646"
        self.panel = "#222c43" if self.dark else "#fff4df"
        self.accent = "#f1cc85" if self.dark else "#78552d"
        self.im = Image.new("RGB", (WIDTH, HEIGHT), self.paper)
        self.d = ImageDraw.Draw(self.im)
        for margin, weight in [(24,4), (33,1)]:
            self.d.rectangle((margin,margin,WIDTH-margin,HEIGHT-margin), outline=GOLD, width=weight)
        self.text(65,60,"SHADOWS OVER VELLORIN   /   YEAR 860 ATLAS",21,self.accent,True)
        self.text(65,95,REGISTRY["sheets"][sheet],55,self.ink,True)
        self.d.rounded_rectangle((1491,60,1599,147),radius=10,outline=GOLD,width=2)
        self.d.text((1545,104),sheet,font=font(39),fill=self.accent,anchor="mm")
        self.im.paste(ImageOps.fit(art,(1534,350),centering=(0.5,0.5)),(65,175))
        self.text(65,535,"Painted vignette · illustrative scenery",16,self.muted)
        self.d.line((65,568,1599,568),fill=GOLD,width=2)

    def text(self, x, y, copy, size, color=None, bold=False):
        self.d.text((x,y),copy,font=font(size,"-Bold" if bold else ""),fill=color or self.ink)

    def panel_box(self,x,y,w,h,title):
        self.d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill=self.panel,outline=GOLD,width=2)
        size = 25 if self.d.textlength(title, font=font(25, "-Bold")) < w-45 else 21
        self.text(x+20,y+15,title,size,self.accent,True)
        self.d.line((x+20,y+50,x+w-20,y+50),fill=GOLD,width=1)

    def listings(self,x,y,w,groups, stop=1335):
        for group in groups:
            rows = [entry for entry in REGISTRY["labels"] if entry["sheet"] == self.sheet and entry["group"] == group]
            height = 62 + len(rows)*22
            if y+height>stop:
                raise ValueError(f"{self.sheet} group {group} exceeds its column")
            self.panel_box(x,y,w,height,group)
            for i,row in enumerate(rows):
                yy = y+54+i*22
                symbol(self.d,x+23,yy+11,row["symbol"],self.accent)
                size = 18 if row["priority"] == "primary" else 17
                tag = {"proposed":"  · proposed", "unverified":"  · unverified", "historical":"  · historical"}.get(row["status"],"")
                self.text(x+42,yy,row["label"]+tag,size,bold=row["priority"]=="primary")
            y += height+14
        return y

    def link(self,x,y,left,right,style):
        self.text(x,y,left,20,bold=True)
        self.text(x+355,y,right,20,bold=True)
        start = x + max(191, round(self.d.textlength(left,font=font(20,"-Bold")))+15)
        line(self.d,(start,y+13),(x+338,y+13),style,self.accent)

    def bottom(self, detail):
        self.d.line((65,1357,1599,1357),fill=GOLD,width=2)
        self.text(65,1374,REGISTRY["notice"],22,self.accent,True)
        self.text(65,1411,detail,19,self.muted)
        self.text(65,1444,"Closing reference   /   Year 860 · Day 365 · 23:58 · ENDED",18,self.muted)


def render(sheet, art):
    plate=Plate(sheet,art)
    if sheet=="I":
        plate.listings(65,591,495,["Regions","Terrain and waters","Unplaced and historical labels"])
        plate.listings(585,591,495,["Cities and settlements"])
        plate.listings(1105,591,494,["Expedition and archival sites"])
        plate.panel_box(585,1150,1014,174,"Sourced travel · historical legs, current passability unknown")
        routes = [route for route in REGISTRY["connections"] if route["sheet"] == "I" and route["status"] == "historical"]
        for i, route in enumerate(routes):
            left, right = (LABELS[endpoint]["label"] for endpoint in route["endpoints"])
            x=603+490*(i//2)
            y=1211+39*(i%2)
            size = 15 if len(left) > 24 else 17
            plate.text(x,y,left,size,bold=True)
            start = x + max(178, round(plate.d.textlength(left, font=font(size, "-Bold"))) + 10)
            line(plate.d,(start,y+10),(x+260,y+10),route["style"],plate.accent)
            plate.text(x+275,y,right,17,bold=True)
        plate.bottom("Panel grouping does not establish borders or adjacency. DSI Academy belongs in Greyhaven Valley.")
    elif sheet=="II":
        y=plate.listings(65,591,665,["Separate properties","Other properties and sites"])
        plate.panel_box(65,y,665,190,"Stewardship and separate identities")
        for i,copy in enumerate(["Ashvale Estate is Aric’s ancestral family home.",
                                 "Ashvale Lodge is Theron’s earlier commercial holding.",
                                 "Briarstone Cottage belongs to House Ashvale.",
                                 "The Observatory of First Light is separate."]):
            plate.text(85,y+59+i*27,copy,17)
        y=plate.listings(755,591,844,["Commercial Estate inset"])
        plate.panel_box(755,y,844,187,"Estate particulars")
        for i,copy in enumerate(["The gold star marks Theron’s closing location.",
                                 "The vessel is documented. Its exact berth and hangar are unplaced.",
                                 "Healing Springs retains a separate commitment.",
                                 "Facility grouping conveys association. Paths and footprints are unsurveyed."]):
            plate.text(775,y+58+i*26,copy,18)
        plate.panel_box(65,1163,1534,165,"Commercial Estate · facility relationships")
        for x, title, detail, icon in [
            (95,"Arena grounds","Ashvale Grand Arena","property"),
            (570,"Botanical division","Worldroot Grove · Eternal Orchard · Evergreen Trail","forest"),
            (1125,"Works and research","Godforge · Celestial Observatory","arcane"),
        ]:
            symbol(plate.d,x+10,1243,icon,plate.accent)
            plate.text(x+34,1228,title,22,bold=True)
            plate.text(x+34,1262,detail,16,plate.muted)
        plate.bottom("The three properties have separate identities. The estate inset shows facilities by association.")
    elif sheet=="III":
        plate.listings(65,591,520,["Gateway and far-side sites"])
        plate.listings(610,591,510,["Worldroot"])
        plate.listings(1145,591,454,["Diaspora and civilization leads"])
        plate.panel_box(65,950,970,330,"Authenticated connections")
        plate.link(88,1019,"Aetherion","Elaris","solid-luminous")
        plate.text(88,1054,"Solid luminous · verified bidirectional living gateway",19,plate.muted)
        plate.link(88,1112,"Hollow Veil Boundary","Worldroot","dotted-glowing")
        plate.text(88,1147,"Dotted glowing · tested outward living transit via Hollow Veil infrastructure",18,plate.muted)
        plate.text(88,1190,"Other routes and unconditional return remain unverified.",19,plate.muted)
        plate.panel_box(1061,950,538,330,"Diaspora evidence")
        for i,copy in enumerate(["Verdant Refuge · peaceful contact", "Ivory Expanse · partial exploration",
                                 "Sevenfold Haven · authenticated 4/7", "Further passage remains unverified."]):
            plate.text(1081,1020+i*44,copy,20)
        plate.bottom("Dimensional links express tested passage. Plate spacing conveys neither distance nor terrestrial adjacency.")
    else:
        plate.listings(65,591,720,["Celestial landmarks"])
        y=plate.listings(810,591,789,["Unresolved frontier","People and custodians"])
        plate.panel_box(810,y,789,213,"Frontier cautions")
        lines=["Outer Silence · dangerous, extracosmic and unresolved.",
               "Unmaking Presence · unresolved side note; no plotted position.",
               "Archive and Ancient Celestial Structure are separate labels.",
               "Dawnforge’s technical catalog remains pending."]
        for i,copy in enumerate(lines):
            plate.text(830,y+62+i*32,copy,20)
        plate.panel_box(65,955,720,369,"Selected frontier symbols · schematic")
        for x,y,title,glyph in [
            (105,1049,"Crystal Ring System","celestial"),
            (405,1103,"Silent Convergence","celestial"),
            (160,1204,"Eternal Barrier","arcane"),
            (472,1252,"Outer Silence","unresolved"),
        ]:
            symbol(plate.d,x,y,glyph,plate.accent)
            plate.text(x+22,y-15,title,20,bold=True)
        plate.bottom("Celestial labels represent discoveries. Decorative rings and stars do not establish coordinates or flight paths.")
    return plate.im


def main():
    art=Image.open(HERE / "year860-atlas-vignettes.webp").convert("RGB")
    w,h=art.size
    for index,sheet in enumerate(REGISTRY["sheets"]):
        col,row=index%2,index//2
        crop=art.crop((col*w//2+2,row*h//2+2,(col+1)*w//2-2,(row+1)*h//2-2))
        render(sheet,crop).save(HERE / f"year860-expanded-atlas-sheet-{sheet.lower()}.png",optimize=True)


if __name__ == "__main__":
    main()
