"""Optional profile claims and scoped menu reviews from original character owners."""
from dataclasses import dataclass

if __package__:
    from .culinary_system import Evidence
    from .validate import require
else:
    from culinary_system import Evidence
    from validate import require

FIELDS = set("""favorite-dish favorite-ingredient favorite-beverage preferred-flavor preferred-texture disliked-food
dietary-requirement allergy intolerance physiological-restriction religious-practice dining-habit family-recipe
regional-familiarity culinary-experience food-memory hospitality-preference""".split())
RESTRICTIONS = {"dietary-requirement", "allergy", "intolerance", "physiological-restriction", "religious-practice"}
EVIDENCE = {"personal-statement", "observed-choice", "repeated-preference", "established-restriction",
            "third-party-claim", "unverified-assumption"}


@dataclass(frozen=True)
class Preference:
    id: str
    character: str
    field: str
    value: str
    evidence: str
    source_ref: str
    disclosed_to: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Profile:
    character: str
    owner_ref: str
    claims: tuple[Preference, ...] = ()


def preference_context(profile, persona, *, verified_sources=(), gm=False):
    require(profile.character and profile.owner_ref, "culinary profile must reference its original owner")
    require(len({claim.id for claim in profile.claims}) == len(profile.claims), "duplicate preference claim")
    rows = []
    for claim in profile.claims:
        require(claim.id and claim.character == profile.character and claim.field in FIELDS
                and claim.evidence in EVIDENCE and claim.value and claim.source_ref, "invalid preference claim")
        if not gm and (not persona or persona not in claim.disclosed_to or claim.source_ref not in verified_sources
                       or claim.evidence in {"third-party-claim", "unverified-assumption"}):
            continue
        status = "established" if claim.source_ref in verified_sources else "unverified"
        if claim.evidence in {"observed-choice", "third-party-claim", "unverified-assumption"}:
            status = "observation" if claim.evidence == "observed-choice" and status == "established" else "unverified"
        if claim.field in RESTRICTIONS and claim.evidence not in {"personal-statement", "established-restriction"}:
            status = "unverified"
        row = {"field": claim.field, "value": claim.value, "evidence": claim.evidence, "status": status}
        if gm:
            row["source_ref"] = claim.source_ref
        rows.append(row)
    return {"character": profile.character, "preferences": rows, "status": "scoped" if rows else "unknown"}


@dataclass(frozen=True)
class MenuIngredient:
    id: str
    verified_tags: frozenset[str] | None
    substitute_for: str | None = None
    compatibility: Evidence = Evidence()


def menu_compatibility(profile, persona, ingredients, *, verified_sources=(), coverage=Evidence(), gm=False):
    assessment = preference_context(profile, persona, verified_sources=verified_sources, gm=gm)
    rows = assessment["preferences"]
    restrictions = {row["value"] for row in rows if row["field"] in RESTRICTIONS and row["status"] == "established"}
    dislikes = {row["value"] for row in rows if row["field"] == "disliked-food" and row["status"] == "established"}
    favorites = {row["value"] for row in rows if row["field"] in {"favorite-ingredient", "preferred-flavor", "preferred-texture"}
                 and row["status"] == "established"}
    conflicts, unknown, preference_notes = [], [], []
    for ingredient in ingredients:
        if ingredient.substitute_for and ingredient.compatibility.value is False:
            conflicts.append(ingredient.id)
            continue
        if ingredient.verified_tags is None or ingredient.substitute_for and ingredient.compatibility.value is not True:
            unknown.append(ingredient.id)
            continue
        tags = ingredient.verified_tags | {ingredient.id}
        if tags & restrictions:
            conflicts.append(ingredient.id)
        if tags & dislikes:
            preference_notes.append((ingredient.id, "known-dislike"))
        if tags & favorites:
            preference_notes.append((ingredient.id, "known-preference"))
    complete = coverage.value is True and set(coverage.refs) <= set(verified_sources) and bool(ingredients)
    return {"status": "incompatible" if conflicts else "compatible" if complete and not unknown else "unresolved",
            "conflicts": tuple(conflicts), "unverified_ingredients": tuple(unknown),
            "preference_notes": tuple(preference_notes), "restrictions_reviewed": complete,
            "acceptance": None, "enjoyment": None}
