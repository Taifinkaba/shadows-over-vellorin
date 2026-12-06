"""Pure rules for directional social assessments and campaign calendar reviews."""
from decimal import Decimal, ROUND_HALF_UP
import re

SIGNED = {"friendship", "trust", "respect", "romance", "loyalty"}
ATTRIBUTES = SIGNED | {"familiarity", "attraction", "fear"}
ROMANTIC = {"attraction", "romance"}
DOMAINS = {"social", "professional", "adventuring", "romantic"}
TIERS = {
    "awful": ("0.50", "1.25"), "poor": ("0.75", "1.10"),
    "neutral": ("1", "1"), "good": ("1.15", "1"), "amazing": ("1.25", "1"),
}
SIGNED_THRESHOLDS = (-80, -60, -30, -1, 0, 19, 39, 59, 79, 94, 100)
UNSIGNED_THRESHOLDS = (0, 19, 39, 59, 79, 94, 100)
LABELS = {
    "friendship": "Hatred|Enemy|Disliked|Unfriendly|Neutral|Friendly|Casual friend|Friend|Close friend|Best friend|Exceptional bond",
    "trust": "Complete distrust|Deep distrust|Suspicious|Wary|Neutral|Cautious trust|Developing trust|Trusted|Highly trusted|Deep trust|Exceptional trust",
    "romance": "Strong aversion|Repelled|Uncomfortable|Unreceptive|No interest|Mild interest|Crush|Romantic interest|Strong affection|Deep attachment|Profound love",
    "respect": "Contempt|Disdain|Dismissive|Skeptical|Neutral|Acknowledgment|Emerging regard|Respected|High regard|Deep esteem|Exceptional esteem",
    "loyalty": "Committed opposition|Open opposition|Disaffected|Reluctant|Unaligned|Tentative support|Reliable support|Loyal|Devoted|Deep allegiance|Exceptional loyalty",
    "familiarity": "Unfamiliar|Recognizes|Acquainted|Familiar|Well known|Intimately familiar|Exceptional familiarity",
    "attraction": "No attraction|Faint attraction|Mild attraction|Clear attraction|Strong attraction|Intense attraction|Exceptional attraction",
    "fear": "No fear|Unease|Apprehension|Concern|Fear|Dread|Terror",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score(value, minimum, maximum):
    require(value is None or type(value) is int and minimum <= value <= maximum,
            f"expected null or an integer in {minimum}..{maximum}: {value!r}")


def bounds(attribute):
    require(attribute in ATTRIBUTES, f"unknown relationship attribute: {attribute}")
    return (-100 if attribute in SIGNED else 0, 100)


def describe_attribute(attribute, value):
    score(value, *bounds(attribute))
    if value is None:
        return "Unknown"
    limits = SIGNED_THRESHOLDS if attribute in SIGNED else UNSIGNED_THRESHOLDS
    return next(label for ceiling, label in zip(limits, LABELS[attribute].split("|")) if value <= ceiling)


def derive_relationship_labels(direction, reverse=None, statuses=()):
    a = direction["attributes"]
    labels = []

    def at_least(key, threshold):
        return a[key] is not None and a[key] >= threshold

    if at_least("friendship", 60):
        labels.append("Close friend")
    elif at_least("friendship", 20):
        labels.append("Casual friend")
    elif at_least("familiarity", 20):
        labels.append("Acquaintance")
    if at_least("trust", 40):
        labels.append("Trusted associate")
    if at_least("loyalty", 60):
        labels.append("Loyal companion")
    if "sworn-ally" in statuses:
        labels.append("Sworn ally")
    if "former-friend" in statuses:
        labels.append("Former friend")
    if "rival" in statuses and at_least("respect", 40):
        labels.append("Respected adversary")
    if "professional-rival" in statuses:
        labels.append("Professional rival")
    if "expedition-ally" in statuses and a["trust"] is not None and a["trust"] < 0:
        labels.append("Reluctant ally")
    if "declared-enemy" in statuses and a["friendship"] is not None and a["friendship"] <= -60:
        labels.append("Bitter enemy")
    if "estranged-family" in statuses:
        labels.append("Estranged family member")
    if at_least("friendship", 80) and at_least("trust", 80):
        labels.append("Deeply connected")
    if reverse is not None and at_least("romance", 20):
        other = reverse["attributes"]["romance"]
        if other is not None:
            labels.append("Unrequited crush" if other <= 0 else "Romantic tension")
    return labels or ["Unknown"]


def eligible(profile):
    """Adult sapience and maturity require independent sourced verification."""
    return bool(profile and profile.get("romantic_eligibility") == "verified-adult-sapient"
                and profile.get("eligibility_source_refs"))


def calculate_compatibility(source_profile, target_profile, domain, experiences=()):
    require(domain in DOMAINS, "unknown compatibility domain")
    if domain == "romantic" and not (eligible(source_profile) and eligible(target_profile)):
        return {"tier": None, "factors": [], "available": False}
    factors = []
    if not source_profile or not target_profile:
        return {"tier": None, "factors": factors, "available": True}
    source = source_profile.get("compatibility_preferences", {}).get(domain, {})
    target = target_profile.get("compatibility_traits", {}).get(domain, [])
    for key, weight in (("welcomes", 1), ("conflicts", -1)):
        for trait in sorted(set(source.get(key, [])) & set(target)):
            factors.append({"evidence": trait, "weight": weight})
    for observed in experiences:
        require(observed["source_refs"] and type(observed["weight"]) is int
                and -2 <= observed["weight"] <= 2, "compatibility experience requires evidence")
        factors.append(observed)
    total = sum(factor["weight"] for factor in factors)
    tier = None if not factors else "awful" if total <= -3 else "poor" if total < 0 else (
        "amazing" if total >= 3 else "good" if total > 0 else "neutral")
    return {"tier": tier, "factors": factors, "available": True}


def calculate_relationship_delta(attribute, current_value, base_delta, compatibility=None,
                                 repetition=0, consequential=False):
    minimum, maximum = bounds(attribute)
    score(current_value, minimum, maximum)
    require(current_value is not None, "unknown score requires an explicit baseline assessment")
    require(type(base_delta) is int and -100 <= base_delta <= 100, "invalid base delta")
    require(compatibility is None or compatibility in TIERS, "invalid compatibility tier")
    require(type(repetition) is int and repetition >= 0, "invalid repetition count")
    # Consequential harm always bypasses compatibility and repetition discounts.
    factor = Decimal(1) if consequential else Decimal(TIERS[compatibility or "neutral"][base_delta < 0])
    repeat = Decimal(1) if consequential or base_delta < 0 else Decimal(("1", ".5", ".25", "0")[min(3, repetition)])
    scaled = int((base_delta * factor * repeat).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    after = min(maximum, max(minimum, current_value + scaled))
    return {"after": after, "applied_delta": after - current_value,
            "modifier": str(factor * repeat), "unknown_compatibility_fallback": compatibility is None and not consequential}


def campaign_minutes(stamp):
    if stamp is None:
        return None
    require(isinstance(stamp, dict) and set(stamp) == {"year", "day", "time"}, "invalid campaign date fields")
    year, day, clock = (stamp[key] for key in ("year", "day", "time"))
    require(type(year) is int and year >= 0 and type(day) is int and 1 <= day <= 365, "invalid campaign date")
    require(clock is None or isinstance(clock, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", clock),
            "invalid campaign time")
    if clock is None:
        return None
    hour, minute = map(int, clock.split(":"))
    return ((year * 365 + day - 1) * 24 + hour) * 60 + minute


def add_campaign_minutes(stamp, minutes):
    absolute = campaign_minutes(stamp)
    require(absolute is not None and type(minutes) is int and minutes >= 0, "exact outside-world time required")
    day, time = divmod(absolute + minutes, 1440)
    year, offset = divmod(day, 365)
    hour, minute = divmod(time, 60)
    return {"year": year, "day": offset + 1, "time": f"{hour:02d}:{minute:02d}"}


def evaluate_sentiment_expiration(sentiment, campaign_date):
    if sentiment["status"] != "active" or sentiment["persistence"] not in {"temporary", "fading"}:
        return sentiment["status"]
    end = campaign_minutes(sentiment.get("expires_at"))
    now = campaign_minutes(campaign_date)
    return "expired" if end is not None and now is not None and now >= end else "active"


def relationship_review(direction, commitments, sentiments, campaign_date):
    """Flag review opportunities without inferring breaches, decay, or actions."""
    now = campaign_minutes(campaign_date)
    due = []
    for commitment in commitments:
        deadline = campaign_minutes(commitment.get("deadline"))
        if commitment["status"] in {"pending", "accepted", "in-progress"} and (
                now is not None and deadline is not None and now >= deadline):
            due.append(commitment["id"])
    last = campaign_minutes(direction.get("last_interaction_at"))
    return {
        "elapsed_since_interaction_minutes": now - last if now is not None and last is not None and now >= last else None,
        "due_commitment_reviews": due,
        "expired_sentiment_reviews": [s["id"] for s in sentiments
                                     if s["status"] == "active" and evaluate_sentiment_expiration(s, campaign_date) == "expired"],
    }


def evaluate_attraction(source_profile, target_profile, observed_traits):
    """Return preference matches without assigning an attraction score or consent."""
    if not eligible(source_profile) or not eligible(target_profile):
        return {"available": False, "matches": [], "conflicts": [], "assessment": None}
    preferences = source_profile.get("romantic_preferences", {})
    matches = sorted(set(observed_traits) & set(preferences.get("preferred_traits", [])))
    conflicts = sorted(set(observed_traits) & set(preferences.get("dealbreakers", [])))
    return {"available": True, "matches": matches, "conflicts": conflicts, "assessment": None}


def assess_group(group, membership, observations, campaign_date):
    """Build a reviewed group assessment from explicit field observations."""
    members = set(group["assessed_members"])
    require(members and members <= set(membership), "group assessment includes a departed or unknown member")
    require(campaign_minutes(campaign_date) is not None, "group assessment requires exact campaign time")
    attributes = dict(group["attributes"])
    sources = list(group["field_trial_refs"])
    for observation in observations:
        key = observation["attribute"]
        require(key in attributes and observation["source_refs"], "group observation requires field evidence")
        score(observation["value"], 0, 100)
        attributes[key] = observation["value"]
        sources.extend(observation["source_refs"])
    return {**group, "attributes": attributes, "field_trial_refs": list(dict.fromkeys(sources)),
            "last_assessed_at": campaign_date}


def after_scene(stamp, scene):
    """Compare known date parts without pretending an unknown hour is midnight."""
    stamp_minutes = campaign_minutes(stamp)
    scene_minutes = campaign_minutes(scene)
    if stamp is None or scene is None:
        return False
    stamp_day = (stamp["year"], stamp["day"])
    scene_day = (scene["year"], scene["day"])
    if stamp_day != scene_day:
        return stamp_day > scene_day
    return stamp_minutes is not None and scene_minutes is not None and stamp_minutes > scene_minutes
