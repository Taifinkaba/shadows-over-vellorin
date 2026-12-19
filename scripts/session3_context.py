"""Generate an owner-linked GM package outside the public checkout."""
from pathlib import Path
import argparse
import json
import os

if __package__:
    from .session_bridge import startup, handoff, release_check
    from .session4 import validate_checkpoint, validate_finances
    from .validate import read_json, require
else:
    from session_bridge import startup, handoff, release_check
    from session4 import validate_checkpoint, validate_finances
    from validate import read_json, require


def package(root):
    release_check(root)
    checkpoint = read_json(root / "state/checkpoint.json")
    ledger = read_json(root / "state/finance-ledger.json")
    validate_checkpoint(root, checkpoint)
    validate_finances(root, checkpoint, ledger)
    scene = startup(root, scene=True)
    company = {"garrun-flintbeard", "veyla-thornroot", "fenn-quickwhistle", "iselle-moonbrook",
               "elira-dawnpetal", "rhovan-ashfang", "morga-ironroot", "sylvara-emberveil"}
    owners = company | {"theron-ashvale", "lady-vespara", "barrow", "crossroads-company",
                        "theron-skills", "theron-spells", "theron-abilities", "shadow-legion",
                        "venom-persona", "eternal-mind", "contract-registry"}
    entries = read_json(root / "index.json")["entries"]
    files = {r["path"] for r in entries if r["visibility"] == "gm-reference"
             and (r["id"] in owners or r["type"] in {"items", "properties", "quests"})}
    files.update(r for r in read_json(root / "state/relationships/registry.json")["records"]
                 if any(name in r for name in company | {"duskiel", "venom"}))
    files.update(["state/session4.json", "state/progression/day277-migration.json", "AGENTS.md", "governance/precedence.md", "state/next-chat-handoff.md",
                  "state/inventory/references.json", "state/open-verifications.md",
                  "docs/narration-format.md", checkpoint["source"]])
    return dict(scope="GM only. Never forward to observers. Earlier readings are historical where superseded.",
                handoff=handoff(root), scene=scene, checkpoint=checkpoint, accounts=ledger["wandering_accounts"],
                references={path: (root/path).read_text() for path in sorted(files)}, index=entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    target = parser.parse_args().output.resolve()
    root = Path(__file__).resolve().parents[1]
    require(not target.is_relative_to(root), "Keep GM context outside the public checkout")
    data = package(root)
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
