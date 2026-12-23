"""Derive VNIR views from existing authorities, and propose non-canonical names."""
import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations, product
import json
from pathlib import Path
from random import Random
import re
import unicodedata

if __package__:
    from .character_context import directory, read_sheet
    from .species_registry import normalized as lineage_key
    from .validate import read_json, repository_file, require
else:
    from character_context import directory, read_sheet
    from species_registry import normalized as lineage_key
    from validate import read_json, repository_file, require

ROOT = Path(__file__).resolve().parents[1]
STORE = Path("state/naming")
PERSON_TYPES = {"characters", "creatures"}
SPECIES_REF = "entities/mechanics/species-and-lineage-registry.md"
ACCESS_REF = "state/characters/access.json"
PERSONA_REF = "state/relationships/registry.json"
UNKNOWN_FIELDS = ("given_name", "additional_given_names", "surname", "family_name", "clan_name", "house_name",
                  "patronymic", "matronymic", "titles", "nicknames", "earned_epithets", "historical_names",
                  "naming_structure", "species_id", "cultural_origin_id", "birthplace_id", "residence_id",
                  "pronunciation", "first_appearance_ref")
STRUCTURES = {"mononym", "given-family", "family-given", "multiple-given", "patronymic", "matronymic",
              "clan", "noble-house", "geographic-byname", "occupational-byname", "religious",
              "earned-epithet", "chosen", "mononym-with-title", "compound-surname", "multiple-family",
              "place-name", "organization-name", "vessel-name", "item-name", "quest-name", "botanical-name"}
DEFAULT_STRUCTURES = {"characters": "given-family", "creatures": "mononym", "locations": "place-name",
                      "factions": "organization-name", "items": "item-name", "quests": "quest-name"}
ROOTS = ("voss vance vane vale thorn ash vael ael ely dusk shadow iron frost ember veil kael lyra garrick "
         "mira elara vesper silas sovereign eternal ancient grand").split()


def name_key(label):
    text = unicodedata.normalize("NFKD", label.casefold())
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in text if not unicodedata.combining(c))))


def index_entries(root):
    entries = read_json(root / "index.json")["entries"]
    result = {r["id"]: r for r in entries}
    require(len(result) == len(entries), "VNIR: duplicate stable entity ID")
    return result


def kinship(root):
    policy = read_json(root / ACCESS_REF)
    result = defaultdict(set)
    for edge in policy["public_connections"]:
        if edge["category"] == "family":
            result[edge["source"]].add(edge["target"])
            result[edge["target"]].add(edge["source"])
    return result


def naming_row(ident, label, kind, visibility, source, *, status=None, aliases=(), family=(), species=None):
    return dict.fromkeys(UNKNOWN_FIELDS) | {
        "entity_id": ident, "canonical_name": label, "entity_type": kind, "aliases": list(aliases),
        "species_id": species, "confirmed_family_refs": sorted(family), "current_status": status,
        "visibility": visibility, "source_refs": [source], "verification_status": "indexed-reference",
    }


def derive_registry(root, *, public=True, catalog=None):
    root = Path(root)
    index = index_entries(root)
    family = kinship(root)
    species = json.loads(re.search(r"```json\n(.*?)\n```", (root / SPECIES_REF).read_text(), re.S)[1])
    lineages = {lineage_key(name): row["id"] for row in species["lineages"]
                if row["canon_existence"] == "confirmed" for name in [row["name"], *row["aliases"]]}
    if not public:
        rows = []
        for ident, item in index.items():
            if item["visibility"] == "gm-secret":
                # For completeness count the owner but preserve the restricted label behind the private boundary.
                rows.append(naming_row(ident, None, item["type"], "gm-restricted", "index.json", status=item["status"]))
                continue
            sheet = read_sheet(root / item["path"]) if item["type"] in PERSON_TYPES else {}
            row = naming_row(ident, sheet.get("name") or item["title"], item["type"], "gm-reference",
                             item["path"], status=item["status"], family=family.get(ident, ()),
                             aliases=sheet.get("aliases") or (),
                             species=lineages.get(lineage_key(sheet.get("ancestry") or "")))
            identity = sheet.get("living_profile", {}).get("sections", {}).get("identity", {})
            for field in UNKNOWN_FIELDS:
                claim = identity.get(field, {})
                if claim.get("evidence") in {"established-played", "player-approved-design"}:
                    row[field] = claim["value"]
            rows.append(row)
        return sorted(rows, key=lambda r: r["entity_id"])

    policy = read_json(root / STORE / "publication.json")
    personas = read_json(root / PERSONA_REF)["public_identity_refs"]
    catalog = catalog if catalog is not None else directory(root)
    rows = []
    for person in catalog["people"]:
        ident = person["id"]
        if ident not in index:
            continue
        item = index[ident]
        identity = person["sections"].get("identity_reference", {})
        row = naming_row(ident, person["name"], item["type"], "reviewed-player", ACCESS_REF,
                         status=person["living_status"], aliases=person["aliases"], family=family[ident],
                         species=lineages.get(lineage_key(person["species"] or "")))
        row["source_refs"].append(item["path"])
        for field in UNKNOWN_FIELDS:
            if field in identity:
                row[field] = identity[field]["value"]
        rows.append(row)
    for ident, name in personas.items():
        rows.append(naming_row(ident, name, "public-persona", "public", PERSONA_REF))
    for ident in policy["noncharacter_ids"]:
        item = index[ident]
        rows.append(naming_row(ident, item["title"], item["type"], "reviewed-player", item["path"]))
    return sorted(rows, key=lambda r: r["entity_id"])


def find_name(rows, query):
    """Exact IDs win; a normalized spelling or alias may have multiple owners."""
    identified = [row for row in rows if row["entity_id"] == query]
    if identified:
        return identified
    key = name_key(query)
    return [r for r in rows if key and key in {name_key(label) for label in [r["canonical_name"], *r["aliases"]] if label}]


def config(root):
    return read_json(Path(root) / STORE / "resources.json")


def scene_ids(catalog, *, party=None, faction=None, location=None, recent=()):
    selected = set(recent)
    for row in catalog["people"]:
        if (party and party in row["factions"]) or (faction and faction in row["factions"]):
            selected.add(row["id"])
        if location and name_key(location) in {name_key(p) for p in row["locations"]}:
            selected.add(row["id"])
    return selected


def exact_names(rows):
    names = defaultdict(set)
    for row in rows:
        for label in [row["canonical_name"], *row["aliases"]]:
            if label and (key := name_key(label)):
                names[key].add(row["entity_id"])
    return names


def compare_name(label, rows, thresholds, *, local=(), pronunciation=None, excluding=None,
                 given_name=None, entity_type="characters"):
    key = name_key(label)
    proposed_given = name_key(given_name or label).partition(" ")[0]
    findings = []
    for row in rows:
        ident = row["entity_id"]
        if ident == excluding:
            continue
        keys = [name_key(label) for label in [row["canonical_name"], *row["aliases"]] if label]
        category = None
        if key and key in keys:
            category = "persona-collision" if row["entity_type"] == "public-persona" else "exact"
        elif (entity_type == row["entity_type"] == "characters" and proposed_given
              and proposed_given in {name_key(row["given_name"] or row["canonical_name"]).partition(" ")[0],
                                     *(name_key(alias).partition(" ")[0] for alias in row["aliases"] if alias)}):
            category = "shared-scene-given-name" if ident in local else "shared-given-name"
        elif pronunciation and row["pronunciation"] and pronunciation == row["pronunciation"]:
            category = "pronunciation"
        elif any(min(len(key), len(other)) >= thresholds["min_similarity_length"]
                 and SequenceMatcher(None, key, other, autojunk=False).ratio()
                 >= thresholds["local_similarity" if ident in local else "similarity"] for other in keys):
            category = "similar"
        if category:
            severity = "error" if category in {"exact", "persona-collision"} else "strong-warning" if ident in local else "warning"
            findings.append({"entity_id": ident, "category": category, "severity": severity, "scene": ident in local})
    return findings


def lexical_frequencies(rows, thresholds):
    people = [name_key(row["canonical_name"]).split() for row in rows
              if row["entity_type"] == "characters" and row["canonical_name"]]
    tokens = [token for parts in people for token in parts]
    width = thresholds["affix_length"]
    titles = {"lady", "lord", "captain", "elder", "ser", "master", "mistress", "warden", "duke", "duchess", "king", "queen"}
    given = Counter(next(word for word in parts if word not in titles)
                    for parts in people if any(word not in titles for word in parts))
    ending = Counter(parts[-1] for parts in people if len(parts) > 1)
    leading = Counter(token[:width] for token in tokens if len(token) >= width)
    trailing = Counter(token[-width:] for token in tokens if len(token) >= width)
    patterns = Counter(root for token in tokens if len(token) >= 2 for root in ROOTS
                       if token.startswith(root) or token.endswith(root))
    raw_people = [row["canonical_name"] for row in rows if row["entity_type"] == "characters" and row["canonical_name"]]
    structures = Counter("hyphenated" if "-" in name else f"{len(name.split())}-word" for name in raw_people)
    compounds = Counter(part for name in raw_people for part in name_key(name).split()[1:]
                        if any(part.endswith(ending) and len(part) > len(ending) + 2
                               for ending in ("root", "vale", "brook", "mere", "veil", "stone", "wood", "field")))
    noncharacter = Counter(term for row in rows if row["entity_type"] not in PERSON_TYPES and row["canonical_name"]
                           for term in name_key(row["canonical_name"]).split() if term in ROOTS[-4:])
    return {"given_name_proxies": given, "surname_proxies": ending, "prefixes": leading,
            "suffixes": trailing, "roots": patterns, "structures": structures,
            "compound_endings": compounds, "noncharacter_terms": noncharacter}


def audit(rows, thresholds):
    exact = exact_names(rows)
    canonical = exact_names([{**row, "aliases": []} for row in rows])
    # Compare canonical names only once for the global spelling audit. Alias checks happen in the workflow.
    named = [(r["entity_id"], name_key(r["canonical_name"])) for r in rows if r["canonical_name"]]
    cutoff, minimum = thresholds["similarity"], thresholds["min_similarity_length"]
    similar = []
    for (left, first), (right, second) in combinations(named, 2):
        if (first != second and min(len(first), len(second)) >= minimum
                and 2 * min(len(first), len(second)) >= cutoff * (len(first) + len(second))
                and SequenceMatcher(None, first, second, autojunk=False).ratio() >= cutoff):
            similar.append((left, right))
    return {"by_type": dict(Counter(r["entity_type"] for r in rows)),
            "owners": len(rows), "named_owners": len(named), "distinct_spellings": len(exact),
            "distinct_canonical_spellings": len(canonical),
            "exact": {key: sorted(ids) for key, ids in canonical.items() if len(ids) > 1},
            "alias_collisions": {key: sorted(ids) for key, ids in exact.items()
                                 if len(ids) > 1 and len(canonical[key]) < len(ids)},
            "similar": similar,
            "frequencies": lexical_frequencies(rows, thresholds)}


def candidate_names(rows, resources, *, count=5, seed=None, local=(), structure="given-family",
                    pack="vellorin-original", vetted_given=(), vetted_family=(), entity_type="characters"):
    require(pack in resources["packs"] and structure in resources["packs"][pack]["structures"],
            "requested pack does not support that naming structure")
    require(1 <= count <= 30, "request between 1 and 30 candidate names")
    require(entity_type in DEFAULT_STRUCTURES,
            "unsupported candidate entity type")
    guide = resources["packs"][pack]
    rng = Random(seed)
    if guide["mode"] == "synthetic":
        sounds = guide["phonotactics"]
        given = ["".join(parts).capitalize() for parts in product(sounds["onsets"], sounds["medials"], sounds["codas"])]
        bynames = sounds["bynames"]
        if structure in guide["entity_forms"]:
            family = guide["entity_forms"][structure]
        elif structure == "geographic-byname":
            family = [name for name in bynames if name.startswith("of ")]
        elif structure in {"occupational-byname", "earned-epithet"}:
            family = [name for name in bynames if not name.startswith("of ")]
        else:
            family = given
    else:
        given, family = list(vetted_given), list(vetted_family)
        require(given and (structure == "mononym" or family), "research packs need reviewed, same-tradition components")
    require(all(name_key(s) for s in [*given, *family]), "empty name component")
    frequency = lexical_frequencies(rows, resources["thresholds"])
    attempts = []
    seen = set()
    for _ in range(2000):
        first = rng.choice(given)
        second = rng.choice(family) if structure != "mononym" else ""
        if first == second:
            continue
        name = first if structure == "mononym" else (
            f"{second} {first}" if structure == "family-given" else f"{first} {second}")
        key = name_key(name)
        if key in seen:
            continue
        seen.add(key)
        findings = compare_name(name, rows, resources["thresholds"], local=local,
                                given_name=first, entity_type=entity_type)
        if any(hit["severity"] != "warning" for hit in findings):
            continue
        tokens = key.split()
        width, cap = (resources["thresholds"][k] for k in ("affix_length", "frequency"))
        flags = []
        if (frequency["given_name_proxies"][tokens[0]] >= cap
                or len(tokens) > 1 and frequency["surname_proxies"][tokens[-1]] >= cap):
            flags.append("repeated-name-component")
        if any(frequency["prefixes"][word[:width]] >= cap or frequency["suffixes"][word[-width:]] >= cap
               for word in tokens if len(word) >= width):
            flags.append("repeated-affix")
        if findings:
            flags.append("similar-existing-spelling")
        attempts.append({"name": name, "structure": structure, "entity_type": entity_type, "warnings": flags})
        if len(attempts) == count:
            break
    return attempts


def reviewed_exceptions(root, public_rows):
    """Only emit the established distinction when each owner is already independently visible."""
    ids = {r["entity_id"] for r in public_rows}
    review = read_json(Path(root) / STORE / "collision-review.json")
    originals = read_json(Path(root) / review["authority"])["reviews"]
    cases = {key: originals[row["authority_position"]] for key, row in review["cases"].items()
             if row["expected_status"] == "distinct-records"}
    cases.update(review["same_name_exceptions"])
    return [{"case_id": key, "entity_ids": sorted(case["entity_ids"]), "classification": "confirmed-distinct"}
            for key, case in cases.items()
            if len(set(case["entity_ids"])) > 1 and set(case["entity_ids"]) <= ids]


def audit_summary(root, reviewed_base):
    thresholds = config(root)["thresholds"]
    rows = derive_registry(root)
    public = audit(rows, thresholds)
    trusted = audit(derive_registry(root, public=False), thresholds)
    counts = {key: trusted[key] for key in ("by_type", "owners", "named_owners", "distinct_spellings",
                                             "distinct_canonical_spellings")}
    counts.update(exact_canonical_group_count=len(trusted["exact"]),
                  alias_collision_group_count=len(trusted["alias_collisions"]),
                  similar_canonical_pair_count=len(trusted["similar"]),
                  sealed_label_count=trusted["owners"] - trusted["named_owners"])
    watched = trusted["frequencies"]
    counts["watchlist_counts"] = {key: watched["roots"][key] + watched["noncharacter_terms"][key] for key in ROOTS}
    public["similar_pair_count"] = len(public.pop("similar"))
    public["frequencies"] = {key: dict(counter.most_common(12)) for key, counter in public["frequencies"].items()}
    public["publicly_clear_exceptions"] = reviewed_exceptions(root, rows)
    review = read_json(Path(root) / STORE / "collision-review.json")["cases"]
    return {"schema_version": 1, "reviewed_base_revision": reviewed_base, "thresholds": thresholds,
            "indexed_coverage_and_aggregate_audit": counts, "reviewed_public_audit": public,
            "identity_review_count": len(review),
            "unresolved_identity_reviews": sum(r["expected_status"] == "candidate-unverified" for r in review.values()),
            "existing_distinct_record_reviews": sum(r["expected_status"] == "distinct-records" for r in review.values())}


def naming_context(root, *, party=None, faction=None, location=None, recent=(), species=None, limit=12):
    catalog = directory(root)
    rows = derive_registry(root, catalog=catalog)
    visible = scene_ids(catalog, party=party, faction=faction, location=location, recent=recent)
    resource = config(root)
    cap = resource["thresholds"]["frequency"]
    frequencies = lexical_frequencies(rows, resource["thresholds"])
    patterns = {key: {part: count for part, count in entries.most_common(8) if count >= cap}
                for key, entries in frequencies.items() if key in {"given_name_proxies", "surname_proxies", "prefixes", "suffixes"}}
    selected = [r for r in rows if r["entity_id"] in visible]
    region = next((ident for ident in resource["regions"] if name_key(ident) == name_key(location or "")), None)
    return {"scene_names": [{"id": r["entity_id"], "name": r["canonical_name"], "aliases": r["aliases"]}
                            for r in selected[:limit]],
            "frequent_patterns": patterns, "region_convention": resource["regions"].get(region),
            "species_naming_guidance": resource["species_guidance"].get(lineage_key(species or "")),
            "pack_ids": list(resource["packs"]),
            "exceptions": [e for e in reviewed_exceptions(root, rows) if set(e["entity_ids"]) & visible]}


def apply_exceptions(findings, exceptions, owner):
    pairs = [set(record["entity_ids"]) for record in exceptions if owner in record["entity_ids"]]
    for hit in findings:
        if any(hit["entity_id"] in pair for pair in pairs):
            hit["severity"] = "approved-exception"
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("index", "resolve", "context", "audit", "audit-summary", "check", "candidates"))
    parser.add_argument("label", nargs="?")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--party")
    parser.add_argument("--faction")
    parser.add_argument("--location")
    parser.add_argument("--species")
    parser.add_argument("--pronunciation")
    parser.add_argument("--owner")
    parser.add_argument("--recent", action="append", default=[])
    parser.add_argument("--recent-name", action="append", default=[])
    parser.add_argument("--pack", default="vellorin-original")
    parser.add_argument("--structure")
    parser.add_argument("--entity-type", default="characters")
    parser.add_argument("--given", action="append", default=[])
    parser.add_argument("--family", action="append", default=[])
    parser.add_argument("--seed", type=int)
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    root = args.root
    scene = dict(party=args.party, faction=args.faction, location=args.location, recent=args.recent)
    if args.mode == "audit-summary":
        result = audit_summary(root, args.label)
    elif args.mode == "context":
        result = naming_context(root, **scene, species=args.species, limit=max(0, args.limit))
    else:
        catalog = directory(root)
        rows = derive_registry(root, catalog=catalog)
        resources = config(root)
        if args.mode == "index":
            result = rows
        elif args.mode == "audit":
            result = audit(rows, resources["thresholds"])
        elif args.mode == "resolve":
            if not args.label:
                parser.error("resolve needs a name, alias or public ID")
            result = find_name(rows, args.label)
        else:
            local = scene_ids(catalog, **scene)
            for number, name in enumerate(args.recent_name, 1):
                ident = f"temporary-scene-name-{number}"
                rows.append(naming_row(ident, name, "characters", "scene-only", ACCESS_REF))
                local.add(ident)
            if args.mode == "check":
                if not args.label:
                    parser.error("check needs a proposed name")
                result = compare_name(args.label, rows, resources["thresholds"], local=local,
                                      pronunciation=args.pronunciation, excluding=args.owner,
                                      given_name=next(iter(args.given), None), entity_type=args.entity_type)
                if any(r["entity_id"] == args.owner for r in find_name(rows, args.label)):
                    result = apply_exceptions(result, reviewed_exceptions(root, rows), args.owner)
            else:
                trusted = derive_registry(root, public=False)
                # Omit hidden owner names and warnings from the result. Check them only as a fail-closed filter.
                public_ids = {r["entity_id"] for r in rows}
                private = [r for r in trusted if r["entity_id"] not in public_ids and r["canonical_name"]]
                choices = candidate_names(rows, resources, count=min(30, max(1, args.limit) + 8),
                                          seed=args.seed, local=local, pack=args.pack,
                                          structure=args.structure or DEFAULT_STRUCTURES.get(args.entity_type),
                                          entity_type=args.entity_type, vetted_given=args.given, vetted_family=args.family)
                result = [r for r in choices if not any(
                    h["severity"] == "error" for h in compare_name(r["name"], private, resources["thresholds"]))]
                result = result[:max(0, args.limit)]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
