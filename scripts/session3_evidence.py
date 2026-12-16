"""Index the supplied transcript locally. Hits are evidence candidates, never postings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
TAGS = {
    "calendar": r"\bday[s]?\s*\d|\d+:\d+",
    "correction": r"correct|replac|rewrit|supersed|revis|retcon|disregard|instead",
    "money": r"\b(?:GP|SP|CP)\b|paid|settle|wage|deposi|refund|royalt",
    "roll": r"\bd\d+|\d+d\d+|\bDC\b|roll|initiative|^\d{1,2}$",
    "inventory": r"\blb\b|\bkg\b|quantity|transfer|consum|gift|purchase|recover|storage",
    "progression": r"mastery|experience|\bXP\b|certif|experiment|research|level",
    "legion": r"shadow|imprint|legion|arise|\bSS\d+",
    "pending": r"propos|unconfirmed|pending|scheduled|unverified|tomorrow",
    "condition": r"\bHP\b|\bMP\b|injur|damage|parasite|treat|fatigue",
    "relationship": r"trust|affection|familiarity|romantic|consent|boundary|promise",
}


def build(source, target):
    if target.resolve().is_relative_to(ROOT):
        raise ValueError("Private evidence must stay outside the public checkout")
    data = json.loads((ROOT / "state/session3.json").read_text())["transcript"]
    raw = source.read_text(encoding="utf-8")
    lines = raw.splitlines()
    if hashlib.sha256(raw.encode()).hexdigest() != data["sha256_lf"] or len(lines) != data["lines"]:
        raise ValueError("Different transcript revision. Verify line anchors first.")
    rules = {k: re.compile(v, re.I) for k, v in TAGS.items()}
    os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    con = sqlite3.connect(target)
    try:
        with con:
            con.execute("CREATE VIRTUAL TABLE evidence USING fts5(text, tags, preceding_stamp UNINDEXED)")
            stamp = None
            for number, line in enumerate(lines, 1):
                if re.search(r"Year 862.+Day[s]? \d+", line):
                    stamp = number
                tags = [name for name, rule in rules.items() if rule.search(line)]
                if number in data["replacement_markers"]:
                    tags.append("reviewed")
                con.execute("INSERT INTO evidence(rowid,text,tags,preceding_stamp) VALUES(?,?,?,?)",
                            (number, line, " ".join(tags), stamp))
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
