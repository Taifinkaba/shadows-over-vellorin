"""Scope a board or journal to reviewed facts before rendering or GPT retrieval."""
from dataclasses import dataclass
from html import escape
from hashlib import sha256
from collections import Counter

if __package__:
    from .quests import EDGES, live_id, owners
    from .validate import read_json, require
else:
    from quests import EDGES, live_id, owners
    from validate import read_json, require

BOARD = set("title issuer primary rank compensation deadline eligibility availability location restrictions accepted".split())
JOURNAL = set("title primary secondary terms deadline progress evidence obligations verification payments follow-up "
              "participants relationships reputation eligibility history".split())
ACTIVE = {"Accepted", "Active", "Suspended", "Postponed", "Partially completed", "Objectives resolved",
          "Submitted", "Verified", "Payment authorized", "Disputed", "Unresolved"}
SECTIONS = {"active", "guild", "independent", "personal", "company", "investigation", "research",
            "completed", "history", "board", "journal"} | JOURNAL


@dataclass(frozen=True)
class Card:
    """One separately reviewed projection, never a raw quest object or GM payload."""
    key: str
    status: str
    section: str
    region: str | None
    fields: tuple[tuple[str, str], ...]
    source: str
    persona: str | None = None


def references(root, subject):
    """Only extract already published, scoped statements still present in the owner."""
    data = read_json(root / "state/quests/references.json")
    for item in data:
        if item["key"] != subject:
            continue
        source = root / item["owner"]
        if sha256(source.read_bytes()).hexdigest() != item["sha256"]:
            continue
        yield Card(subject, item["status"], item["section"], item["region"],
                   tuple(item["fields"].items()), item["owner"], item["persona"])


def context(root, persona, *, section=None, subject=None, region=None, cards=(), grants=(), public=()):
    """Exact grants bind the whole immutable card, including its status and wording."""
    if section not in SECTIONS or not persona or (section == "board" and not region):
        return []
    if section != "board" and not subject and not region:
        return []
    proposals = read_json(root / "state/quests/proposals.json")
    names = {p["title"].casefold() for p in proposals}
    result = []
    existing = {key.casefold() for key in owners(root)} if section == "board" else set()
    candidates = [*cards, *references(root, subject)] if subject else cards
    for card in candidates:
        if not isinstance(card, Card) or not live_id(card.key) or not card.source:
            continue
        if (subject and card.key != subject) or (region and card.region != region):
            continue
        fields = dict(card.fields)
        if (len(fields) != len(card.fields) or not fields.get("title")
                or not all(isinstance(value, str) for value in fields.values())
                or fields["title"].casefold() in names):
            continue
        if section == "board":
            if (card.status != "Available" or card.section != "board" or not fields.keys() <= BOARD
                    or card.key.casefold() in existing):
                continue
            if card.persona is None:
                if card not in public:
                    continue
            elif card.persona != persona or (persona, card) not in grants:
                continue
        else:
            if (card.persona != persona or (persona, card) not in grants or not fields.keys() <= JOURNAL
                    or card.section not in {"guild", "company", "research", "personal", "investigation", "independent"}
                    or card.status not in ACTIVE | {"Closed", "Paid", "Historical", "Withdrawn", "Failed",
                                                    "Abandoned", "Expired", "Completed by another party"}):
                continue
            if section == "active" and card.status not in ACTIVE:
                continue
            if section == "completed" and card.status not in {"Closed", "Paid", "Completed by another party"}:
                continue
            if section in JOURNAL:
                if section not in fields:
                    continue
                fields = {k: v for k, v in fields.items() if k in {"title", section}}
            elif section not in {"journal", "active", "completed", card.section}:
                continue
        summary = {"status": card.status, **fields}
        if summary not in result:
            result.append(summary)
    return result


def render(root, persona, queries, *, cards=(), grants=(), public=()):
    """Generate accessible, initially closed panels from the same disclosure checks."""
    output = []
    for query in queries:
        rows = context(root, persona, cards=cards, grants=grants, public=public, **query)
        if not rows:
            continue
        label = escape(query["section"].replace("-", " ").title())
        output.append(f"<details><summary>{label} ({len(rows)})</summary>")
        for row in rows:
            output.append("<dl>")
            for key, value in row.items():
                output.append(f"<dt>{escape(key.title())}</dt><dd>{escape(value)}</dd>")
            output.append("</dl>")
        output.append("</details>")
    return "\n".join(output)


def validate_quests(root):
    routes = owners(root)
    schema = read_json(root / "state/quests/schema.json")
    proposals = read_json(root / "state/quests/proposals.json")
    require(Counter(p["category"] for p in proposals) == {"guild": 9, "independent-or-personal": 9, "concept": 10},
            "quest design coverage")
    require(len({p["proposal_id"] for p in proposals}) == len({p["title"].casefold() for p in proposals}) == 28,
            "duplicate quest proposal")
    for p in proposals:
        require(p["proposal_id"].startswith("proposal-") and p["proposal_id"] not in routes
                and p["adoption"] == "proposed-template" and p["source_ref"] and p["required_review"]
                and p["unresolved"] and p["overlap_to_review"], "invalid design or live collision")
        if p["category"] == "concept":
            require(all(p[k] is None for k in ("rank", "duration", "compensation_cp", "other_compensation",
                                                "timing", "refundable_surety_cp")), "unverified concept terms")
        amount = p["compensation_cp"]
        require(amount is None or type(amount) is int and amount >= 0, "invalid proposed copper")
    for item in read_json(root / "state/quests/references.json"):
        require(routes.get(item["key"]) == item["owner"] and item["fields"].keys() <= JOURNAL
                and item["persona"] and list(references(root, item["key"])), "stale journal source")
    for key, values in schema.items():
        require(values and len(values) == len(set(values)), f"invalid quest vocabulary {key}")
    require(set(schema["states"]) == set(EDGES).union(*EDGES.values(), {"Historical", "Proposed template"}),
            "lifecycle and schema disagree")
    require({"primary_objective_refs", "secondary_objective_refs", "hidden_objective_refs", "visibility",
             "accepted_compensation", "offered_compensation", "source_refs"} <= set(schema["quest"])
            and {"evidence_requirements", "alternative_resolution_refs", "visibility"} <= set(schema["objective"]),
            "lost quest boundaries")
    return routes
