"""Verify and project the source-linked magic taxonomy without applying gameplay effects."""
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .validate import read_json, repository_file, require
else:
    from validate import read_json, repository_file, require

DIRECTORY = Path("state/magic")
GROUP_COUNTS = dict(core=8, elemental=5, advanced=8, specialized=21, draconic=5, engineering=10)
ROUTE_FIELDS = ("source_refs", "spell_refs", "ability_refs", "research_refs", "equipment_refs",
                "certification_refs", "historical_refs")
EDGE_FIELDS = ("parent_discipline_refs", "prerequisite_discipline_refs", "related_discipline_refs")


def registry(root):
    return read_json(root / DIRECTORY / "discipline-registry.json")["disciplines"]


def validate_discipline_graph(rows):
    by_id = {row["discipline_id"]: row for row in rows}
    require(len(by_id) == len(rows), "duplicate magic discipline ID")
    canonical = {r["canonical_name"].casefold() for r in rows}
    aliases = [name.casefold() for row in rows for name in row["alternate_names"]]
    require(len(canonical) == len(rows) and len(aliases) == len(set(aliases))
            and not canonical.intersection(aliases), "ambiguous discipline name or alias")
    completed = set()

    def visit(ident, visiting):
        require(ident not in visiting, "circular magical parent or prerequisite")
        if ident in completed:
            return
        row = by_id[ident]
        for target in (*row["parent_discipline_refs"], *row["prerequisite_discipline_refs"]):
            visit(target, visiting | {ident})
        completed.add(ident)

    for ident, row in by_id.items():
        for field in EDGE_FIELDS:
            require(set(row[field]) <= by_id.keys() - {ident}, "invalid magical relationship")
        if row["classification"] == "hybrid":
            require(len(row["parent_discipline_refs"]) > 1, "hybrid needs multiple parent disciplines")
    for ident in by_id:
        visit(ident, set())


def technique_audit(root, source_refs):
    """Count review dispositions without assigning any candidate a new capability."""
    totals = Counter()
    for source in source_refs:
        data = read_json(repository_file(root, source, "technique review"))
        for row in data["techniques"].values():
            totals[(row["definition_status"], row["functional_certification"])] += 1
    return [{"definition_status": status, "functional_certification": cert, "count": count}
            for (status, cert), count in sorted(totals.items())]


def validate_magic(root):
    directory = root / DIRECTORY
    if not directory.is_dir():
        return
    schema = read_json(directory / "schema.json")
    Draft202012Validator.check_schema(schema)
    data = read_json(directory / "discipline-registry.json")
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, error.message if error else "")
    rows = data["disciplines"]
    require(Counter(row["candidate_group"] for row in rows) == GROUP_COUNTS, "magic taxonomy coverage differs")
    validate_discipline_graph(rows)
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    secret_paths = {row["path"] for row in index.values() if row["visibility"] == "gm-secret"}
    for row in rows:
        require(row["source_refs"], "magic discipline lacks source evidence")
        for field in ROUTE_FIELDS:
            for source in row[field]:
                require(source not in secret_paths, "restricted owner requires private storage")
                repository_file(root, source, "magic discipline source")
        for ident in (*row["institutional_refs"], *row["known_practitioners"]):
            require(ident in index and index[ident]["visibility"] != "gm-secret", "invalid magical authority ID")
        quote = row["source_quote"]
        if quote:
            require(any(quote in (root / source).read_text() for source in row["source_refs"]),
                    f'{row["discipline_id"]}: missing magic evidence quote')
    authority = read_json(directory / "authority-references.json")
    require(authority["schema_version"] == 1 and authority["tiers"] ==
            ["Basic", "Intermediate", "Advanced", "Signature", "Ultimate", "Supreme"], "invalid tier framework")
    require(len(authority["forms"]) == 6 and all(set(row["candidate_tiers"]) <= set(authority["tiers"])
                                               for row in authority["forms"]), "invalid education references")
    for source in [authority["precedence_ref"], *(p for paths in authority["source_routes"].values() for p in paths),
                   *(row["source_ref"] for row in authority["terminology"]),
                   *(row["source_ref"] for row in authority["historical_pool_refs"])]:
        require(source not in secret_paths, "restricted source requires private storage")
        repository_file(root, source, "magic authority reference")
    known_ids = {row["discipline_id"] for row in rows}
    links = set()
    for link in authority["relationship_references"]:
        edge = (link["from"], link["to"], link["kind"])
        require(edge not in links and {link["from"], link["to"]} <= known_ids
                and link["from"] != link["to"] and link["kind"] in authority["relationship_kinds"]
                and link["qualification"], "invalid sourced magical relationship")
        links.add(edge)
        require(link["source_ref"] not in secret_paths, "restricted relationship evidence")
        repository_file(root, link["source_ref"], "magical relationship evidence")
    require(technique_audit(root, authority["technique_sources"]), "missing technique evidence")
    intake = read_json(directory / "proposal-intake.json")
    require(intake["claimed_candidate_count"] == 247 and
            (not intake["recovered_individual_candidates"] or intake["source_status"] == "names-and-titles-only"
             and len(set(intake["recovered_individual_candidates"])) == len(intake["recovered_individual_candidates"]) == 247),
            "spell intake changed without a reviewed source")
