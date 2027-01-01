"""Serve the player-filtered atlas on loopback only."""
import argparse
from functools import lru_cache
import secrets
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from campaign_library import Library, FACETS
from living_world_context import continuation_sheet, domain_context, essential_context, trusted_environment
from character_context import art_manifest, directory
from culinary_context import ACTIONS, PANELS, workspace_panel
from character_artwork import ART_MIMES, CANDIDATE
from cartography import default_theme, scene
from worldforge import ACTIVE_EDITION, approved, edition_inputs, journey, load_atlas, player_export, straight_line

STATIC={
    "/campaign": (HERE/"campaign.html","text/html"),
    "/campaign.css": (HERE/"campaign.css","text/css"),
    "/campaign.js": (HERE/"campaign.js","text/javascript"),
    "/people": (HERE/"people.html","text/html"),
    "/artwork-review": (HERE/"artwork-review.html","text/html"),
    "/artwork-review.js": (HERE/"artwork-review.js","text/javascript"),
    "/people.js": (HERE/"people.js","text/javascript"),
    "/people.css": (HERE/"people.css","text/css"),
    "/cartography.json": (ROOT/"maps/cartography/design-system.json","application/json"),
    "/": (HERE/"index.html","text/html"),
    "/app.js": (HERE/"app.js","text/javascript"),
    "/style.css": (HERE/"style.css","text/css"),
    "/leaflet.js": (HERE/"node_modules/leaflet/dist/leaflet.js","text/javascript"),
    "/leaflet.css": (HERE/"node_modules/leaflet/dist/leaflet.css","text/css"),
}
for roman in ("i","ii","iii","iv"):
    STATIC[f"/history/{roman}.png"]=(ROOT/f"artwork/maps/year860-expanded-atlas-sheet-{roman}.png","image/png")


@lru_cache(maxsize=2)
def library(gm):
    return Library(ROOT, gm=gm)


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if not self.path.startswith("/api/campaign"):
            super().log_request(code, size)

    def campaign(self, query):
        auth = self.headers.get("Authorization", "")
        secret = self.server.campaign_key
        gm = bool(secret and secrets.compare_digest(auth.encode(), ("Bearer " + secret).encode()))
        if auth and not gm:
            return self.send(403, "application/json", b'{"error":"Access denied"}')
        try:
            action = query.get("action", "home")
            lib = library(gm)
            if action == "home":
                featured = [r for r in lib.rows.values() if r.get("art") and "party" in r["sections"]]
                options = self.server.campaign_options if gm else {}
                env = None
                if options.get("weather_path") or options.get("weather_region"):
                    env = trusted_environment(ROOT, weather_path=options["weather_path"],
                                              weather_region=options["weather_region"])
                result = dict(gm=gm, sections=lib.sections, facets=sorted(FACETS), featured=featured[:6],
                              summary=essential_context(ROOT, scope="gm" if gm else "public", environment=env))
            elif action == "handoff" and gm:
                result = {"text": continuation_sheet(ROOT)}
            elif action == "panel" and gm:
                result = domain_context(ROOT, query["section"], scope="gm",
                                        checkpoint_id=query.get("checkpoint"),
                                        startup_options=self.server.campaign_options)
            elif action == "culinary-index" and gm:
                result = {"panels": PANELS, "actions": ACTIONS}
            elif action == "culinary-panel" and gm:
                result = {"value": workspace_panel(ROOT, query["section"], gm=True, persona=None,
                           checkpoint_id=query.get("checkpoint"), subject=query.get("subject"))}
            elif action == "record":
                result = lib.dossier(query["id"])
            elif action == "search":
                filters = {k:v for k,v in query.items() if k in FACETS}
                result = lib.search(query.get("section", ""), query.get("q", ""), filters=filters,
                                    offset=int(query.get("offset","0")), limit=18)
            else:
                raise ValueError()
            return self.send(200, "application/json", json.dumps(result, ensure_ascii=False).encode())
        except (ValueError, KeyError, OSError):
            return self.send(404, "application/json", b'{"error":"Unavailable"}')

    def send(self, status, mime, content):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            return

    def do_GET(self):
        target=urlsplit(self.path)
        query={key:values[0] for key,values in parse_qs(target.query).items()}
        if target.path == "/api/campaign":
            return self.campaign(query)
        if target.path in STATIC:
            path,mime=STATIC[target.path]
            if path.is_file():
                return self.send(200,mime,path.read_bytes())
        if target.path == "/api/people":
            data = directory(ROOT, include_candidates=query.get("review") == "1")
            return self.send(200, "application/json", json.dumps(data, ensure_ascii=False).encode())
        if target.path.startswith("/people-art/"):
            art_id = target.path.removeprefix("/people-art/")
            record = next((row for row in art_manifest(ROOT)["records"]
                           if row["id"] == art_id and row["public"] and row["file"]
                           and (row["approval"] != CANDIDATE or query.get("review") == "1")), None)
            if record:
                path = (ROOT / record["file"]).resolve()
                if path.is_relative_to(ROOT / "artwork") and path.is_file() and path.suffix in ART_MIMES:
                    return self.send(200, ART_MIMES[path.suffix], path.read_bytes())
        if target.path in {"/api/atlas","/api/route","/api/distance","/api/scene"}:
            try:
                atlas=load_atlas(query.get("draft")=="1", edition=query.get("edition",ACTIVE_EDITION))
                data=player_export(atlas)
                if target.path=="/api/route":
                    data=journey(data,query["from"],query["to"],query.get("mode","walking"),query.get("optimize","distance"),planning=query.get("planning")=="1")
                elif target.path=="/api/distance":
                    data=straight_line(data,query["from"],query["to"])
                elif target.path=="/api/scene":
                    width=int(query["width"])
                    crop=[float(v) for v in query["bounds"].split(",")]
                    if not 100<=width<=4000 or len(crop)!=4 or not all(math.isfinite(v) for v in crop) or min(crop[2:])<=0:
                        raise ValueError("Invalid cartographic viewport")
                    data=scene(data,query["map"],query.get("theme") or None,width,crop,
                               selected=query.get("selected"),
                               label_ids=set(query["labels"].split(",")) if "labels" in query else None)
                else:
                    checkpoint=atlas["checkpoint"]
                    if (checkpoint["featureId"] is None
                            and checkpoint["location"] in {
                                "Sovereign Expedition Caravan at Bellmere Hollow",
                                "Eastern woodland track outside Silverbrook",
                                "Chandler's House, Caelthorne",
                                "Hollow Exchange, Caelthorne",
                                "Roadhouse Mk II, Stonebridge Stables, Thornbridge",
                                "Southern trade road, returning caravan",
                                "Charcoal burner's clearing, eastern woodland, southern trade road",
                                "Unidentified ancient installation, central relic chamber",
                                "Sovereign Expedition Caravan, festival caravan grounds at Theron's Commercial Estate",
                            }):
                        data["checkpoint"]=checkpoint
                    data["defaultThemes"]={mid:default_theme(meta) for mid,meta in data["maps"].items()}
                    data["approvedGroups"]=sorted(approved(*edition_inputs(data["proposalId"])))
                return self.send(200,"application/json",json.dumps(data,ensure_ascii=False).encode())
            except (ValueError,KeyError) as error:
                return self.send(400,"application/json",json.dumps({"error":str(error)}).encode())
        self.send_error(404)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=4173)
    parser.add_argument("--gm", action="store_true", help="Create a temporary local GM link. Keep it private.")
    parser.add_argument("--weather-state", type=Path, help="Trusted local GM weather save")
    parser.add_argument("--weather-region", help="Verified region ID for the local GM projection")
    parser.add_argument("--seasonal-location", help="Verified location ID for local seasonal context")
    parser.add_argument("--clothing-state", type=Path, help="Trusted local GM clothing save")
    opts=parser.parse_args()
    if not opts.gm and any((opts.weather_state, opts.weather_region, opts.seasonal_location, opts.clothing_state)):
        parser.error("private scene inputs require local --gm")
    with ThreadingHTTPServer(("127.0.0.1",opts.port),Handler) as server:
        server.campaign_key = secrets.token_urlsafe(32) if opts.gm else None
        server.campaign_options = dict(weather_path=opts.weather_state, weather_region=opts.weather_region,
                                       seasonal_location=opts.seasonal_location, clothing_path=opts.clothing_state)
        if opts.gm:
            print(f"Private GM: http://127.0.0.1:{server.server_port}/campaign#{server.campaign_key}", file=sys.stderr, flush=True)
        print(f"Worldforge: http://127.0.0.1:{server.server_port}",flush=True)
        server.serve_forever()
