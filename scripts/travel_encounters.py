"""Pure classification. Only an authorized caller supplies a real die and segment ledger."""
from dataclasses import dataclass

REGIONS = {"protected": 4, "patrolled": 2, "countryside": 0, "woodland-unpatrolled": -2,
           "criminal": -4, "lawless-contested": -6}
APPROVED = ((2, "severe-hostile"), (5, "criminal"), (8, "dangerous-creatures"),
            (11, "suspicion-or-hazard"), (14, "travelers"), (17, "uneventful"),
            (19, "discovery"), (20, "rare-opportunity"))
PROPOSED = ((5, "uneventful"), (8, "social"), (10, "commercial"), (12, "wildlife-or-discovery"),
            (14, "environment"), (16, "assistance"), (17, "suspicious"), (19, "hostile"), (20, "exceptional"))


def classify(raw, region=None, *, comparison=False):
    if type(raw) is not int or not 1 <= raw <= 20:
        raise ValueError("expected d20")
    if comparison:
        if region is not None:
            raise ValueError("unmodified proposal only")
        table, adjusted = PROPOSED, raw
    else:
        if region not in REGIONS:
            raise ValueError("unknown regional authority")
        table, adjusted = APPROVED, max(1, min(20, raw + REGIONS[region]))
    return adjusted, next(label for limit, label in table if adjusted <= limit)


@dataclass(frozen=True)
class Check:
    segment: str
    region: str
    evidence: str
    raw: int
    adjusted: int
    category: str


def check(segment, region, evidence, log, die, *, authorized_play=False, meaningful=False):
    """log is the caller's private session mapping, populated from prior receipts."""
    if (authorized_play is not True or meaningful is not True or not segment or segment in log
            or not evidence or region not in REGIONS):
        raise ValueError("unauthorized, repeated or unsupported segment")
    raw = die()
    result = Check(segment, region, evidence, raw, *classify(raw, region))
    log[segment] = result
    return result


def eligible(category, candidates):
    """Filter reviewed local possibilities. No automatic spawn, transaction or combat."""
    if category == "uneventful":
        return ()
    if category not in dict(APPROVED).values() and category not in dict(PROPOSED).values():
        raise ValueError("unknown category")
    return tuple(c["ref"] for c in candidates if c["category"] == category and c.get("ref")
                 and all(c.get(k) for k in ("geography", "mechanics", "availability", "source"))
                 and (category not in {"exceptional", "severe-hostile"} or c.get("danger_evidence")))
