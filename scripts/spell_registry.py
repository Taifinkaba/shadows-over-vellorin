"""Read-only magical definitions, proposal review, and persona-scoped spell routing."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator

if __package__:
    from .campaign_context import permits_ability
    from .magic_combat import spell_costs
    from .validate import read_json, repository_file, require
else:
    from campaign_context import permits_ability
    from magic_combat import spell_costs
    from validate import read_json, repository_file, require

DIRECTORY = Path("state/magic")
GROUPS = dict(core=40, elemental=25, advanced=38, specialized=84, draconic=20, engineering=40)
FLIGHT_OWNER = "entities/mechanics/personal-air-gravity-magic.md"


def load_catalog(root):
    return read_json(Path(root) / DIRECTORY / "spell-registry.json")


def source_payload(text, label):
    match = re.search(rf"(?ms)^```{re.escape(label)}\n(.*?)\n```$", text)
    return json.loads(match[1]) if match else {}


def quoted_costs(root, row):
    """Return only verified original tariffs. The result never applies a discount."""
    locator = row["source_locator"]
    if locator is None:
        return None
    name = row["canonical_name"]
    if locator == "ordinary":
        value = spell_costs(root).get(name)
        return {"mp": value} if value is not None else None
    label, _, group = locator.partition(":")
    source = (root / row["source_ref"]).read_text()
    if label in {"air-magic-spells", "advanced-spells", "staff-tariffs", "personal-tariffs", "ancient-spell-registry"}:
        payload = source_payload(source, label)
        if group:
            payload = payload.get(group, {})
        found = payload.get(name)
        costs = {k: v for k, v in (found or {}).items() if "mp" in k and v is not None}
        if found and label == "air-magic-spells" and name in {"Levitation", "Wind Flight", "Sky Sovereign Flight"}:
            flight_source = (root / FLIGHT_OWNER).read_text()
            flight = re.search(rf"(?m)^\| {re.escape(name)} \| (\d+) MP \| (\d+) MP/min \|", flight_source)
            if flight:
                costs.update(activation_mp=int(flight[1]), sustained_mp_per_minute=int(flight[2]))
        return costs or None
    section = re.search(rf"(?ms)^### {re.escape(locator)}\s*\n(.*?)(?=^### |\Z)", source)
    if section:
        price = re.search(rf"(?m)^\|\s*{re.escape(name)}\s*\|\s*([\d,]+)\s*\|", section[1])
        if price:
            return {"mp": int(price[1].replace(",", ""))}
    return None


def candidate_cost(base, *, eligible):
    """Exact inactive analysis, with fractional costs left unresolved."""
    require(type(base) is int and base >= 0 and type(eligible) is bool, "verified candidate base and eligibility required")
    result = Fraction(base * 3, 5) if eligible else Fraction(base)
    return int(result) if result.denominator == 1 else None


@dataclass(frozen=True)
class VerifiedUse:
    """Trusted scene authorization tied to an exact actor, persona and definition."""
    actor_id: str
    persona: str
    spell_id: str
    policy_action: str
    learned: bool
    certified: bool
    resources_ready: bool
    equipment_ready: bool
    conditions_ready: bool
    observed_by: frozenset[str] = frozenset()


def spell_context(root, persona, *, observer=None, spell=None, discipline=None, tier=None, kind=None, book=None,
                  review=False, available=False, actor=None, verified_uses=()):
    root = Path(root)
    reviewer = observer == "gm" and review
    result = {"spell_references": []}
    if reviewer and book:
        data = read_json(root / DIRECTORY / "proposal-catalog.json")
        sources = [row for row in data["books"] if book.casefold() in {row["sourcebook_id"], row["title"].casefold()}]
        ids = {ident for row in sources for ident in row["candidate_refs"]}
        result.update(sourcebooks=sources, candidate_references=[r for r in data["candidates"] if r["candidate_id"] in ids])
    if reviewer and spell:
        data = read_json(root / DIRECTORY / "proposal-catalog.json")
        result.setdefault("candidate_references", [])
        seen = {r["candidate_id"] for r in result["candidate_references"]}
        result["candidate_references"].extend(r for r in data["candidates"] if r["candidate_id"] not in seen
                    and spell.casefold() in {r["candidate_id"], r["name"].casefold()})
    if not (available or spell or discipline or tier or kind):
        return result
    grants = {u.spell_id: u for u in verified_uses if actor and u.actor_id == actor and u.persona == persona
              and all(x is True for x in (u.learned, u.certified, u.resources_ready, u.equipment_ready, u.conditions_ready))}
    policy = read_json(root / "state/theron-capabilities.json")["venom_policy"] if persona == "venom" and grants else None
    for row in load_catalog(root)["definitions"]:
        ident = row["spell_id"]
        if spell and spell.casefold() not in {ident, row["canonical_name"].casefold()}:
            continue
        if any(value and row[field] != value for field, value in (
                ("primary_discipline_id", discipline), ("tier", tier), ("ability_type", kind))):
            continue
        grant = grants.get(ident)
        usable = grant is not None and row["adoption_status"] == "established"
        if usable and policy:
            usable = row["ability_type"] not in {"active-spell", "transformation"} and (
                permits_ability(policy, grant.policy_action) is True and
                (row["ability_type"] == "equipment-ability" and ident == grant.policy_action or
                 row["ability_type"] in {"passive", "automatic-defense"} and VENOM_PASSIVES.get(ident) == grant.policy_action))
        if available and not usable:
            continue
        if reviewer:
            result["spell_references"].append(row | {"quoted_costs": quoted_costs(root, row),
                                                      "scene_verified": usable})
        elif usable and (observer == "player" or observer in grant.observed_by):
            result["spell_references"].append({"spell_id": ident, "name": row["canonical_name"], "type": row["ability_type"]})
        if len(result["spell_references"]) == 12:
            break
    return result


VENOM_PASSIVES = {
    "empty-presence": "empty-presence",
    "sovereign-harvest": "automatic-harvest",
    "life-steal-and-assimilation": "automatic-life-steal",
    "spirit-mana-assimilation": "passive-mana-assimilation",
    "innate-physical-and-tested-magic-resistance": "natural-resistances",
}


def validate_spells(root):
    if not (root / DIRECTORY / "spell-registry.json").is_file():
        return
    canonical = load_catalog(root)
    proposed = read_json(root / DIRECTORY / "proposal-catalog.json")
    schemas = read_json(root / DIRECTORY / "spell-schema.json")
    for kind, data in (("canonical", canonical), ("proposal", proposed)):
        validator = Draft202012Validator({"$defs": schemas["$defs"], "$ref": "#/$defs/" + kind})
        error = next(validator.iter_errors(data), None)
        require(error is None, error.message if error else "")
    discipline_ids = {r["discipline_id"] for r in read_json(root / DIRECTORY / "discipline-registry.json")["disciplines"]}
    definitions = {row["spell_id"]: row for row in canonical["definitions"]}
    require(len(definitions) == len(canonical["definitions"]), "duplicate magical definition")
    index = read_json(root / "index.json")["entries"]
    secrets = {row["path"] for row in index if row["visibility"] == "gm-secret"}
    for row in canonical["definitions"]:
        require(row["primary_discipline_id"] is None or row["primary_discipline_id"] in discipline_ids,
                "unknown spell discipline")
        require(row["source_ref"] not in secrets, "private spell source must remain separate")
        repository_file(root, row["source_ref"], "spell owner")
    effect_sources = {*canonical["components"], *(i for ids in canonical["components"].values() for i in ids)}
    require(effect_sources <= definitions.keys(), "unknown magical combination component")
    repository_file(root, FLIGHT_OWNER, "independent flight tariff")
    for row in canonical["acquisition_routes"]:
        repository_file(root, row["source_ref"], "acquisition source")
    sources = {}
    seen = set()
    for link in canonical["technique_links"]:
        path = link["source_ref"]
        if path not in sources:
            sources[path] = read_json(repository_file(root, path, "technique owner"))["techniques"]
        ident = link["technique_id"]
        require((path, ident) not in seen and ident in sources[path], "duplicate or unknown technique crosswalk")
        seen.add((path, ident))
        require(all(link[key] == sources[path][ident][key] for key in ("definition_status", "functional_certification")),
                "technique review was changed")
    require(seen == {(path, ident) for path, source in sources.items() for ident in source}, "incomplete technique crosswalk")
    verify_proposal(root, proposed, definitions, discipline_ids)
    intake = read_json(root / DIRECTORY / "proposal-intake.json")
    require(intake["source_status"] == proposed["source_status"] and intake["handoff_extract_ref"] == proposed["source_ref"]
            and set(intake["recovered_individual_candidates"]) == {r["candidate_id"] for r in proposed["candidates"]},
            "intake differs from verified proposal names")


def verify_proposal(root, proposed, definitions, discipline_ids):
    source = repository_file(root, proposed["source_ref"], "supplied proposal extract").read_text()
    books = {r["sourcebook_id"]: r for r in proposed["books"]}
    candidates = {r["candidate_id"]: r for r in proposed["candidates"]}
    require(len(candidates) == len(proposed["candidates"]) == 247 and len(books) == len(proposed["books"]) == 57
            and Counter(r["group"] for r in candidates.values()) == GROUPS, "candidate totals differ")
    seen = set()
    for ident, book in books.items():
        refs = set(book["candidate_refs"])
        require(not refs & seen and refs <= candidates.keys() and book["discipline_id"] in discipline_ids
                and book["source_ref"] == proposed["source_ref"], "invalid sourcebook crosswalk")
        seen.update(refs)
        excerpt = source.split(f'## {book["source_section"]}.', 1)[1].split("\n## ", 1)[0]
        title = f'{book["original_discipline"]} — {book["title"]}:'
        require(title in excerpt, "sourcebook title missing from supplied extract")
        listing = excerpt.split(title, 1)[1].strip().split("\n\n", 1)[0]
        require(set(re.findall(r"(?m)^- (.*?)\.$", listing)) == {candidates[i]["name"] for i in refs},
                "sourcebook candidate names differ from supplied extract")
        for ref in refs:
            row = candidates[ref]
            require(row["sourcebook_id"] == ident and row["discipline_id"] == book["discipline_id"]
                    and row["group"] == book["group"] and set(row["overlap_refs"]) <= definitions.keys()
                    and row["certification_status"] == "uncertified"
                    and all(value is None for value in row["original"].values()), "unsupported proposal activation or value")
    require(seen == candidates.keys(), "proposal candidate lacks sourcebook")
