"""Check a complete, unpublished event commit before opening or updating a PR."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from .shared_events import CHANGE_FIELDS, LIVE, OWNER_FOLDERS, REGISTRY, ROOT, owner_allowed, timestamp, validate_ledger
    from .validate import read_json, require, unique_json, validate
else:
    from shared_events import CHANGE_FIELDS, LIVE, OWNER_FOLDERS, REGISTRY, ROOT, owner_allowed, timestamp, validate_ledger
    from validate import read_json, require, unique_json, validate

CHECKPOINT = "state/checkpoint.json"


def verify_batch(previous, current, old_file, new_file, *, allow_calendar=False):
    """Validate immutable history and whole-file owner transitions; perform no writes."""
    old = previous["events"]
    new = current["events"]
    require(new[:len(old)] == old, "existing shared events are immutable; append a correction")
    effects = [c for e in new[len(old):] if e["reconciliation_status"] in LIVE
               for field in CHANGE_FIELDS for c in e[field]]
    for change in effects:
        path = change["owner_path"]
        before, after = old_file(path), new_file(path)
        require(before != after and after is not None
                and (sha256(before).hexdigest() if before is not None else None) == change["before_sha256"]
                and sha256(after).hexdigest() == change["after_sha256"],
                f"stale or partially applied authority update: {path}")
    def clock(content):
        snapshot = json.loads(content)
        match = re.fullmatch(r"Year (\d+) Day (\d+)", snapshot["date"])
        require(match is not None, "calendar reconciliation needs a normalized checkpoint")
        return (*map(int, match.groups()), snapshot["time"])

    before, after = old_file(CHECKPOINT), new_file(CHECKPOINT)
    original = clock(before)
    for event in new[len(old):]:
        if event["reconciliation_status"] in LIVE and event["event_type"] != "administrative-correction":
            year, day, time = timestamp(event)
            require((year, day, time or "23:59") >= original,
                    f"{event['event_id']}: historical gameplay must use a reference, never live effects")
    if before != after:
        proposed = clock(after)
        # Resource-only changes may update the checkpoint at the same campaign time.
        if original != proposed:
            matching = [event for event in new[len(old):]
                        if event["event_type"] == "calendar-progression"
                        and event["reconciliation_status"] == "reconciled"
                        and timestamp(event) == proposed
                        and any(c["domain"] == "calendar" and c["owner_path"] == CHECKPOINT
                                for c in event["state_changes"])]
            require(allow_calendar and proposed > original and len(matching) == 1,
                    "unauthorized or unreconciled campaign time change")
        require(any(c["owner_path"] == CHECKPOINT for c in effects),
                "checkpoint change lacks a reconciled owner reference")
    return len(new) - len(old)


def verify_commit(root, *, allow_calendar=False, private_before=None, private_after=None):
    root = Path(root).resolve()

    def git(*args, check=True):
        return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True)

    require(not git("status", "--porcelain").stdout, "reconcile a clean, complete Git commit")
    require(git("rev-list", "--parents", "-n", "1", "HEAD").stdout.count(b" ") == 1,
            "reconciliation requires a commit with one parent")

    def file_at(revision, path):
        result = git("show", f"{revision}:{path}", check=False)
        return result.stdout if result.returncode == 0 else None

    old = file_at("HEAD^", REGISTRY)
    previous = json.loads(old, object_pairs_hook=unique_json) if old is not None else {"events": []}
    current = read_json(root / REGISTRY)
    validate(root)
    require(current["events"][:len(previous["events"])] == previous["events"], "public event history is immutable")
    require((private_before is None) == (private_after is None), "provide both private snapshots")
    if private_before is not None:
        snapshots = [Path(path).resolve() for path in (private_before, private_after)]
        require(all(not path.is_relative_to(root) for path in snapshots),
                "private receipts must remain outside the public checkout")
        earlier, later = [read_json(path) for path in snapshots]
        private_rows = earlier["events"]
        require(later["events"][:len(private_rows)] == private_rows, "private event history is immutable")
        validate_ledger(root, {**current, "events": current["events"] + later["events"]},
                        private=True, committed=True)
        # Preserve the public and private prefixes independently, then compare all new effects.
        current = {**current, "events": previous["events"] + private_rows
                   + current["events"][len(previous["events"]):] + later["events"][len(private_rows):]}
        previous = {**previous, "events": previous["events"] + private_rows}

    old_file = lambda path: file_at("HEAD^", path)
    new_file = lambda path: file_at("HEAD", path)
    count = verify_batch(previous, current, old_file, new_file, allow_calendar=allow_calendar)
    new_events = current["events"][len(previous["events"]):]
    claimed = {change["owner_path"] for event in new_events if event["reconciliation_status"] in LIVE
               for field in CHANGE_FIELDS for change in event[field]}
    indexed = {}
    for content in (old_file("index.json"), new_file("index.json")):
        indexed.update({row["path"]: row["type"] for row in json.loads(content)["entries"]})
    domains = OWNER_FOLDERS.keys() | {"calendar", "finance", "relationship"}
    changed = git("diff", "--name-only", "-z", "HEAD^", "HEAD").stdout.decode().split("\0")
    unclaimed = {path for path in changed if path not in claimed
                 and any(owner_allowed(domain, path, indexed) for domain in domains)}
    require(not unclaimed, f"owner changes lack reconciled event references: {sorted(unclaimed)}")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--allow-calendar", action="store_true",
                        help="use only for an independently authorized played session")
    parser.add_argument("--private-before", type=Path)
    parser.add_argument("--private-after", type=Path)
    args = parser.parse_args()
    count = verify_commit(args.root, allow_calendar=args.allow_calendar,
                          private_before=args.private_before, private_after=args.private_after)
    print(f"Verified complete commit with {count} new event references")
