"""Write a filtered JSON atlas. Private overlays are never used in this export."""
import argparse
import json
from pathlib import Path
from worldforge import ACTIVE_EDITION, EDITIONS, load_atlas,player_export

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--draft",action="store_true")
    parser.add_argument("--edition",choices=EDITIONS,default=ACTIVE_EDITION)
    args=parser.parse_args()
    with args.output.open("x") as stream:
        json.dump(player_export(load_atlas(args.draft,edition=args.edition)),stream,ensure_ascii=False,indent=2)
