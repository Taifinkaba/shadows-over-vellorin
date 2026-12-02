"""Serve the player-filtered atlas on loopback only."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from worldforge import ACTIVE_EDITION, approved, edition_inputs, journey, load_atlas, player_export, straight_line

STATIC={
    "/": (HERE/"index.html","text/html"),
    "/app.js": (HERE/"app.js","text/javascript"),
    "/style.css": (HERE/"style.css","text/css"),
    "/leaflet.js": (HERE/"node_modules/leaflet/dist/leaflet.js","text/javascript"),
    "/leaflet.css": (HERE/"node_modules/leaflet/dist/leaflet.css","text/css"),
}
for roman in ("i","ii","iii","iv"):
    STATIC[f"/history/{roman}.png"]=(ROOT/f"artwork/maps/year860-expanded-atlas-sheet-{roman}.png","image/png")


class Handler(BaseHTTPRequestHandler):
    def send(self, status, mime, content):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        target=urlsplit(self.path)
        query={key:values[0] for key,values in parse_qs(target.query).items()}
        if target.path in STATIC:
            path,mime=STATIC[target.path]
            if path.is_file():
                return self.send(200,mime,path.read_bytes())
        if target.path in {"/api/atlas","/api/route","/api/distance"}:
            try:
                data=player_export(load_atlas(query.get("draft")=="1",
                    edition=query.get("edition",ACTIVE_EDITION)))
                if target.path=="/api/route":
                    data=journey(data,query["from"],query["to"],query.get("mode","walking"),query.get("optimize","distance"),planning=query.get("planning")=="1")
                elif target.path=="/api/distance":
                    data=straight_line(data,query["from"],query["to"])
                else:
                    data["approvedGroups"]=sorted(approved(*edition_inputs(data["proposalId"])))
                return self.send(200,"application/json",json.dumps(data,ensure_ascii=False).encode())
            except (ValueError,KeyError) as error:
                return self.send(400,"application/json",json.dumps({"error":str(error)}).encode())
        self.send_error(404)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=4173)
    opts=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",opts.port),Handler) as server:
        print(f"Worldforge: http://127.0.0.1:{server.server_port}",flush=True)
        server.serve_forever()
