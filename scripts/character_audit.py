"""Generate a reproducible per-owner character audit without copying private prose."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

if __package__:
    from .character_context import BASE_COMBAT, ROOT, STORE, active_social, art_manifest, profile_kind, read_sheet, population_sheet, supplemental_registry
    from .validate import read_json
else:
    from character_context import BASE_COMBAT, ROOT, STORE, active_social, art_manifest, profile_kind, read_sheet, population_sheet, supplemental_registry
    from validate import read_json

PHYSICAL = {
    "humanoid": {"height", "weight", "build", "skin", "eyes", "hair"},
    "firbolg": {"height", "weight", "build", "skin", "eyes", "hair", "ears"},
    "tiefling": {"height", "weight", "build", "skin", "eyes", "hair", "horns"},
    "tabaxi": {"height", "weight", "build", "fur", "eyes", "tail"},
    "gnoll": {"height", "weight", "build", "fur", "eyes", "muzzle"},
    "tortle": {"height", "weight", "shell", "shell_condition", "limb_structure"},
    "dragon": {"length", "weight", "wingspan", "scales", "eyes"},
    "wyvern": {"length", "weight", "wingspan", "scales", "eyes"},
    "construct": {"height", "weight", "build"},
    "animal": {"height", "weight", "markings"},
}


def history_matches(root, entities):
    """Return literal-name candidate sources. A mention is not recovered canon."""
    names = defaultdict(list)
    for entity in entities:
        if entity["visibility"] == "gm-secret":
            continue
        name = entity["title"].split(" / ")[0].split(" — ")[0].strip()
        if len(name) >= 4:
            names[name.casefold()].append(entity["id"])
    matches = defaultdict(list)
    if not names:
        return matches
    pattern = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) +
                         r")(?![\w-])", re.IGNORECASE)
    for subdir in ("changes/chronicles", "archive/session-handoffs", "archive/checkpoints", "archive/design-proposals"):
        for file in sorted((root / subdir).glob("*")):
            if file.suffix not in {".md", ".txt", ".json"} or not file.is_file():
                continue
            body = file.read_text(errors="replace")
            for text in {m[0].casefold() for m in pattern.finditer(body)}:
                for ident in names[text]:
                    if len(matches[ident]) < 8:
                        matches[ident].append(file.relative_to(root).as_posix())
    return matches


def audit(root):
    root = Path(root)
    entries = [row for row in read_json(root / "index.json")["entries"] if row["type"] in {"characters", "creatures"} and row["visibility"] != "gm-secret"]
    policy = read_json(root / STORE / "access.json")
    artwork = art_manifest(root)["records"]
    social = active_social(root)
    relationships = read_json(root / "state/relationships/registry.json")
    social_refs = defaultdict(list)
    for ref in relationships["records"]:
        for member in read_json(root / ref)["participants"]:
            social_refs[member].append(ref)
    history = history_matches(root, entries)
    proposals = {row["entity_id"] for row in read_json(root / STORE / "design-queue.json")["proposals"]}
    forms = read_json(root / STORE / "forms.json")["profiles"]
    adopted = supplemental_registry(root, "phase-iv-references.json", "profiles")
    population = supplemental_registry(root, "phase-v-references.json", "profiles")
    decisions = supplemental_registry(root, "phase-iv-decisions.json", "owners")
    proposals -= {i for i,d in decisions.items() if "equipment.visual_attire" in d["adopted"]}
    pending_path = root / STORE / "phase-iii-designs.json"
    pending = read_json(pending_path)["proposals"] if pending_path.is_file() else {}
    reviews = read_json(root / "state/identity-reviews.json")["reviews"]
    rows = []
    for e in entries:
        ident, ref = e["id"], e["path"]
        s = read_sheet(root / ref)
        reference = population_sheet(ident, s, forms, adopted, population)
        kind = profile_kind(reference, e, policy)
        sections = reference.get("living_profile", {}).get("sections", {})
        physical = PHYSICAL.get(kind, set())
        appearance = sections.get("appearance", {})
        combat = {key for key in BASE_COMBAT if s.get(key) is not None}
        combat_roles = r"fighter|adventur|mercenary|archer|ranger|defend|combat|pyroman|sword|scout|warden|assassin|warrior"
        combat_claims = sections.get("combat", {})
        historical_combat = {key for key, claim in combat_claims.items() if claim["scope"] == "historical"}
        historical_only = bool(historical_combat) and not (combat - {"level", "rank"}) and historical_combat == combat_claims.keys()
        has_combat_evidence = bool(combat_claims.keys() - {"prospective_assessment"} or combat - {"level", "rank"} or
                                   re.search(combat_roles, s.get("role") or "", re.IGNORECASE))
        expected_combat = set(BASE_COMBAT) if e["type"] == "characters" and has_combat_evidence and not historical_only else set()
        identified = [key for key in ("name", "ancestry", "sex", "age", "rank", "role") if s.get(key) is not None]
        if ident in population and s:
            new_identity = population[ident]["sections"].get("identity", {})
            route = {"ancestry": "species", "sex": "sex", "age": "reference_age", "role": "profession"}
            identified.extend(key for key, field in route.items() if key not in identified and field in new_identity)
        screened_appearance = {key for key, value in appearance.items()
                               if value["evidence"] in {"established-played", "player-approved-design"}}
        personal_arts = [r for r in artwork if r["entity_id"] == ident and r["file"]]
        conflicts = [r["candidate"] for r in reviews if ident in r["entity_ids"] and r["status"] == "candidate-unverified"]
        if sections.get("skills", {}).get("unverified_progression"):
            conflicts.append("Supplied progression exceeds the latest corroborated mastery reading.")
        missing = {
            "identity": sorted(set(("name", "ancestry", "sex", "age", "role")) - set(identified)) if s else ["structured identity"],
            "appearance": sorted(physical - screened_appearance),
            "combat": sorted(expected_combat - combat),
        }
        stable_sections = sum(bool(v) for v in [identified, screened_appearance, combat, s.get("skills"), s.get("abilities"),
                                                 s.get("equipment"), social.get(ident), personal_arts])
        prose = []
        design = s.get("character_design_profile", {})
        if design and not screened_appearance and design.get("appearance") not in {None, "Use established details only; specific features unassessed."}:
            prose.append("Appearance prose or design is available. Verify individual claims before adoption.")
        if s.get("recorded_context"):
            prose.append("Owner has narrative context.")
        if e["type"] == "creatures" and not sections:
            prose.append("Creature owner carries species-specific narrative and any applicable stat blocks.")
        sources = list(dict.fromkeys([ref]+[i for i in s.get("source_refs", []) if (root / i).is_file()]))
        rows.append(dict(id=ident,type=e["type"],kind=kind,status="reviewed",sources=sources,
            structured_identity_fields=identified, structured_sections=stable_sections, prose_candidates=prose,
            historical_candidate_refs=history.get(ident, []), conflicts=conflicts, missing=missing,
            intentional_unknowns=[k for k in ("personal_cash", "hp", "mp", "defense") if k in s and s[k] is None],
            not_applicable=(["human apparel measurements"] if kind in {"animal","dragon","wyvern","construct","spirit","tortle"} else [])
                         + (["current combat assessment not required"] if not expected_combat else []),
            recoverable_candidates=prose if any(missing.values()) else [],
            intentional_mysteries=["True name, exact age and appearance"] if ident == "lady-vespara" else [],
            historical_combat_fields=sorted(historical_combat),
            restricted_fields=["claims pending visibility review"] if ident not in policy["people"] else [],
            source_reference_fields={k: sorted(name for name,v in values.items() if v["evidence"]=="session-reference")
                                     for k,values in sections.items() if any(v["evidence"]=="session-reference" for v in values.values())},
            social_profile=ident in social, relationship_record_count=len(social_refs[ident]),
            artwork_count=len(personal_arts), approved_artwork=any(r["approval"]=="approved-reference" for r in personal_arts),
            complete_physical=bool(physical) and physical <= screened_appearance,
            complete_combat=bool(expected_combat) and expected_combat <= combat and bool(s.get("abilities")) and bool(s.get("skills")),
            pending_design=ident in proposals,
            next_review="Compare owner prose and historical candidates before adopting values." if any(missing.values()) else "Review provenance before promoting references."))
    adopted_creatures = {row["id"] for row in rows if row["type"] == "creatures" and row["id"] in adopted.keys() | population.keys()}
    summary = dict(count_by_type=dict(Counter(row["type"] for row in rows)),
        count_by_kind=dict(Counter(row.get("kind", "restricted") for row in rows)),
        pending_designs=len(proposals), reviewed_catalog_profiles=len(policy["people"])+len(policy.get("perceptions", {})),
        missing_by_category=dict(Counter(key for entry in rows for key, values in entry.get("missing", {}).items() for _ in values)),
        conflicts=sum(len(row.get("conflicts", [])) for row in rows),
        complete_physical=sum(row.get("complete_physical", False) for row in rows),
        historical_combat_profiles=sum(bool(row.get("historical_combat_fields")) for row in rows),
        dedicated_creature_profiles=len(forms.keys() | adopted_creatures),
        complete_combat=sum(row.get("complete_combat", False) for row in rows),
        social_profiles=sum(row.get("social_profile", False) for row in rows),
        approved_artwork=sum(row.get("approved_artwork", False) for row in rows),
        shipped_artwork_files=sum(bool(a["file"]) for a in artwork))
    for row in rows:
        decision = decisions.get(row["id"])
        if decision:
            row["phase_iv_adoption"] = {key: len(decision[key]) for key in ("adopted", "revised", "rejected", "deferred")}
    if pending:
        for row in rows:
            draft = pending.get(row["id"])
            if not draft:
                continue
            fields = draft.get("physical_design", {}).get("measurements", {})
            dragon_form = draft.get("proposed_true_form", {})
            row["phase_iii_review"] = {
                "batch": draft["batch"],
                "approval": draft["approval"],
                "proposed_measurements": sorted(fields or dragon_form.keys() - {"silhouette"}),
                "proposed_personality": "proposed_social" in draft,
                "proposed_techniques": len(draft.get("proposed_abilities", [])),
            }
    return dict(schema_version=1, summary=summary, owners=rows)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--missing", action="store_true")
    cli.add_argument("--conflicts", action="store_true")
    cli.add_argument("--artwork-missing", action="store_true")
    args=cli.parse_args()
    data=audit(args.root)
    if args.missing or args.conflicts or args.artwork_missing:
        data["owners"]=[r for r in data["owners"] if r["status"]=="reviewed" and
            (not args.missing or any(r["missing"].values())) and
            (not args.conflicts or r["conflicts"]) and (not args.artwork_missing or not r["artwork_count"])]
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__=="__main__":
    main()
