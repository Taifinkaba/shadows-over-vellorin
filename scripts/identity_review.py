"""Flag shared names and aliases without merging established campaign identities."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import yaml

if __package__:
    from .validate import read_json, require
else:
    from validate import read_json, require


def normalize(name):
    return " ".join(re.findall(r"[a-z0-9]+", name.casefold()))


def collision_warnings(root):
    index = read_json(root / "index.json")
    aliases = defaultdict(set)
    tokens = defaultdict(set)
    for row in index["entries"]:
        if row["type"] not in {"characters", "creatures", "locations"} or row["visibility"] == "gm-secret":
            continue
        name = normalize(row["title"])
        aliases[name].add(row["id"])
        for token in set(name.split()) - {"the", "of", "and", "lady", "lord"}:
            tokens[token].add(row["id"])
        if row["type"] == "characters":
            match = re.search(r"## Character sheet\s*```yaml\n(.*?)\n```", (root / row["path"]).read_text(), re.S)
            if match:
                sheet = yaml.safe_load(match[1])["character_sheet"]
                for alias in sheet.get("aliases") or []:
                    aliases[normalize(alias)].add(row["id"])
    return {"exact_name_or_alias": {k: sorted(v) for k, v in sorted(aliases.items()) if len(v) > 1},
            "shared_name_component": {k: sorted(v) for k, v in sorted(tokens.items()) if len(v) > 1}}


def validate_reviews(root):
    records = read_json(root / "state/identity-reviews.json")
    ids = {row["id"] for row in read_json(root / "index.json")["entries"]}
    pairs = set()
    for row in records["reviews"]:
        refs = row["entity_ids"]
        require(refs and len(refs) == len(set(refs)) and set(refs) <= ids, "identity review has invalid entity refs")
        require(row["status"] in {"distinct-records", "candidate-unverified"} and row["evidence_ref"],
                "identity review requires recorded evidence and status")
        require((root / row["evidence_ref"]).is_file(), "identity review evidence missing")
        pair = (tuple(sorted(refs)), row["candidate"])
        require(pair not in pairs, "duplicate identity review")
        pairs.add(pair)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps({"warnings": collision_warnings(args.root), **validate_reviews(args.root)}, indent=2))
