"""In-memory routes into original owners. Public and GM indexes are built separately."""
from collections import Counter
import re

if __package__:
    from .worldforge import ACTIVE_EDITION, load_atlas, player_export
    from .session_bridge import personas
    from .character_context import directory, local_context
    from .name_registry import derive_registry, name_key, SPECIES_REF
    from .economy import load_payload
    from .economy_context import reference_value
    from .guild_context import history
    from .character_progression import progression_view
    from .validate import read_json, repository_file, require
else:
    from worldforge import ACTIVE_EDITION, load_atlas, player_export
    from session_bridge import personas
    from character_context import directory, local_context
    from name_registry import derive_registry, name_key, SPECIES_REF
    from economy import load_payload
    from economy_context import reference_value
    from guild_context import history
    from character_progression import progression_view
    from validate import read_json, repository_file, require

# Navigation is a crosswalk, never an assertion of ownership or access.
ROUTES = {
    "player": "theron-ashvale venom-persona theron-capability-registry theron-skills",
    "party": "crossroads-company crossroads-expedition-wagon party-finances",
    "operations": "shadow-legion crossroads-company ashvale-estate",
    "properties": "chandlers-house briarstone-cottage ashvale-estate ashvale-lodge therons-commercial-estate "
                  "westwind-coastal-estate crownway-property thornroot-family-farm willow-lane-townhouse "
                  "south-gate-freight-storehouse old-lantern-artisan-workshop",
    "businesses": "edrans-produce-traders halvek-timber-trading the-gentle-bloom copperwheel-musical-instruments copper-kettle stone-tankard blackbriar-freight "
                  "silverbrook-honeycomb-hearth-inn business-financial-references therons-commercial-estate "
                  "lockhaven-turning-wheel-inn lockhaven-copperwheel-workshop lockhaven-ink-timber-printing-house "
                  "lockhaven-quiet-oar-tavern gilded-vault-trading-complex ashvale-grand-arena",
    "songs": "duskiel-music-registry songs-along-the-road last-encore",
    "books": "duskiel-research-collection songs-along-the-road",
    "storage": "chandlers-house sovereign-infinite-vault-i year862-salvage-stock",
    "animals": "guild-animal-registry barrow bruno-thornroot",
    "travel": "travel-procedure travel-routes world-geography road-encounter-system",
    "skills": "theron-skills theron-capability-registry",
    "finances": "party-finances year-861-wandering-funds business-financial-references",
    "guilds": "guild-network wayfarers-guild contract-registry",
    "combat": "theron-skills theron-abilities",
    "research": "traveling-botanical-collection duskiel-research-collection",
}
GUIDES = dict(zip("events naming culture agency combat finances inventory magic spells skills books research advanced "
                   "ecology mythology religion organizations underworld guilds quests travel release".split(),
                  "shared-event-ledger naming-conventions cultural-system npc-agency combat-system economy-system "
                  "inventory-system magic-system spell-registry magic-progression magic-education magic-engineering "
                  "advanced-magic ecology-system mythology-system religion-system faction-system underworld-system "
                  "guild-system quest-system travel-system living-world-release".split()))
GUIDES.update(relationships="relationship-system-guide", calendar="campaign-calendar", rules="narration-format",
              sessions="living-world-sessions", characters="character-maintenance")

FACETS = {"species", "region", "location", "type", "organization", "occupation", "rank", "relationship",
          "owner", "status", "visibility", "category", "period", "discovery", "quest", "persona"}


def labels(value):
    if not isinstance(value, (tuple, list, set)):
        value = [value]
    return [str(v) for v in value if v is not None and str(v).strip()]


class Library:
    def __init__(self, root, *, gm=False):
        self.root, self.gm = root, gm is True
        self.rows, self.payloads = {}, {}
        self.people = {p["id"]: p for p in directory(root)["people"]}
        indexed = {e["id"]: e for e in read_json(root/"index.json")["entries"]}
        if self.gm:
            self._owners(indexed)
            self._references(indexed)
            self._thornbridge()
            path = "state/session4.json"
            if (root / path).is_file():
                for record in read_json(root / path)["register"]:
                    self.add("s4:"+record["id"], record["name"], record["sections"], path,
                             "Session IV", record, period="year862-day277")
        for ident, p in self.people.items():
            if self.gm and ident in self.rows:
                continue
            section = indexed.get(ident, {}).get("type", "characters")
            self.add(ident, p["name"], [section], "state/characters/access.json", p["verification"],
                     dict(identity={k:p[k] for k in ("name","species","profession","rank","level","locations","factions")},
                          **p["sections"]), aliases=p["aliases"], visibility="player-reviewed")
        self._atlas()
        for key, row in self.rows.items():
            p = self.people.get(key)
            if p:
                row["art"] = next((a["id"] for a in p["artwork"] if a["approval"].startswith("approved")), None)
                facets = row["facets"]
                for field, source in dict(species="species", region="region", location="locations",
                                          organization="factions", occupation="profession", rank="rank",
                                          relationship="relationship_categories").items():
                    if p.get(source):
                        facets[field] = labels(p[source])
                if p["kind"] == "animal":
                    row["sections"].append("animals")
                if p["kind"] in {"dragon", "wyvern", "animal", "spirit"}:
                    row["sections"].append("companions")
                if "crossroads-company" in p["factions"]:
                    row["sections"].append("party")
                if p["sections"].get("relationships"):
                    row["sections"].append("relationships")
            row["sections"] = sorted(set(row["sections"]))
        self.sections = sorted({group for r in self.rows.values() for group in r["sections"]})

    def add(self, key, title, sections, path, status, payload=None, *, aliases=(), visibility="gm-reference", **facets):
        require(key and key not in self.rows and title and set(facets) <= FACETS, "invalid campaign reference")
        fields = dict(status=status, visibility=visibility, **facets)
        self.rows[key] = dict(id=key, title=title, sections=list(sections), owner=path, status=status,
                              visibility=visibility, aliases=sorted(set(labels(aliases))),
                              facets={k: labels(v) for k, v in fields.items() if labels(v)})
        if payload is not None:
            self.payloads[key] = payload

    def _thornbridge(self):
        """Index handoff observations separately from established identities."""
        path = "state/session3.json"
        data = read_json(self.root / path)

        def entry(key, title, groups, value, aliases=()):
            self.add("s3:"+key, title, groups.split(), path, "Reported", value,
                     aliases=aliases, period="year862-day241")

        for key, title, groups in [
            ("contract", "Beneath Thornbridge", "quests party"),
            ("salvage", "Irrigation salvage", "inventory"),
            ("transport", "Roadhouse Mk II and fleets", "vehicles travel"),
            ("appointment", "Dinner at The Thorned Stag", "relationships"),
            ("affiliations", "Black Banner", "organizations operations"),
            ("legion", "Shadow Legion recruitment", "operations"),
            ("research", "Eternal Mind cycle", "research magic"),
            ("company", "Crossroads Company corrections", "party"),
            ("atlas", "Thornbridge", "locations"),
            ("harvest", "Grand Celestial Harvest", "inventory research"),
            ("pending", "Session 4 pending activities", "operations"),
            ("events", "Session 3 evidence index", "history")]:
            aliases = {"affiliations": ["Black Company", "Rhazek", "Ordelain Estate"],
                       "legion": data["legion"]["recruits"] + data["legion"]["exploration"],
                       "transport": list(data["transport"]["Duskiel"]["vehicles"])}
            entry(key, title, groups, data[key], aliases.get(key, []) + (list(data["legion"]["registry"].values()) if key == "legion" else []))
        for number, point in enumerate(data["atlas"]["points"]):
            title, _, contact = point.rstrip(".").partition(" — ")
            entry(f"site-{number}", title, "locations" + (" businesses" if number < 8 else ""),
                  dict(settlement="Thornbridge", contact=contact or None, reference=point), [contact])
        for key, title in [("encore", "Sovereign Encore Mk I"), ("links", "Guardian Links VI")]:
            entry(key, title, "inventory research", data["construction"][key])
        for name in ("Luna", "Ragnar", "drake"):
            entry(name.lower(), name if name != "drake" else "Rescued drake", "animals companions creatures",
                  dict(report=data["companions"][name], cure_confirmed=False))
        entry("liora", "Liora Fernwhisper", "characters relationships", data["relationships"]["liora"] |
              dict(registration=data["relationships"]["registration"]["Liora Fernwhisper"],
                   fields=data["relationships"]["fields"]))
        entry("kaelen", "Kaelen Ironbranch", "characters",
              dict(outcome="Rescued alive", registration=data["relationships"]["registration"]["Kaelen Ironbranch"],
                   fields=data["relationships"]["fields"]))

    def _atlas(self):
        self.atlas = {}
        data = player_export(load_atlas(edition=ACTIVE_EDITION))
        for key, feature in data["features"].items():
            p = feature["properties"]
            if p["visibility"] != "player" or p["discoveryStatus"] not in {
                    "discovered", "historically-known", "partially-explored"}:
                continue
            view = {k: p.get(k) for k in ("name", "mapId", "category", "placementStatus", "discoveryStatus")}
            view["geometry"] = feature["geometry"]
            if key in self.rows and p.get("entityRef") == self.rows[key]["owner"]:
                self.atlas[key] = view
                self.rows[key]["facets"]["discovery"] = [p["discoveryStatus"]]
                continue
            self.add("atlas:"+key, p["name"], ["locations"], "maps/catalog.json", p["placementStatus"],
                     view, visibility="player-reviewed", type=p["category"], region=p["mapId"],
                     discovery=p["discoveryStatus"], aliases=[key])

    def _owners(self, indexed):
        registry = {r["entity_id"]: r for r in derive_registry(self.root, public=False)}
        geo = {n["id"]: n for n in load_payload(self.root/"entities/mechanics/world-geography.md")["nodes"]}
        for key, e in indexed.items():
            if e["visibility"] != "gm-reference":
                continue
            groups = [{"factions": "organizations", "items": "inventory"}.get(e["type"], e["type"])]
            groups.extend(g for g, keys in ROUTES.items() if key in keys.split())
            for pattern, group in [("wagon|cart-|celestial-ark", "vehicles"), ("guild", "guilds"),
                                   ("magic|spell|mana|draconic", "magic"), ("research|engineering|laboratory", "research"),
                                   ("^route-", "travel"), ("lineage|species", "species")]:
                if re.search(pattern, key):
                    groups.append(group)
            n = geo.get(key, {})
            v = registry[key]
            aliases = labels(v["aliases"]) + labels(v["canonical_name"])
            self.add(key, e["title"], groups, e["path"], e["status"], aliases=aliases,
                     type=n.get("kind", e["type"]), region=[x["id"] for x in n.get("parents", [])],
                     species=v["species_id"], category=e["tags"], discovery=n.get("classification"),
                     period=[t for t in e["tags"] if t.startswith("year")])
        for ident in ROUTES["properties"].split():
            row = self.rows[ident]
            text = (self.root/row["owner"]).read_text()
            if "Unpurchased offer" in text:
                row["status"] = "Unpurchased offer"
                row["facets"]["status"] = [row["status"]]
            if "owner public Duskiel" in text:
                row["facets"]["owner"] = ["duskiel"]
        bloom = self.rows["the-gentle-bloom"]
        if "Elira owns the mobile business alone" in (self.root/bloom["owner"]).read_text():
            bloom["facets"]["owner"] = ["Elira"]
        for row in read_json(self.root/"state/factions/references.json")["organizations"]:
            if row["id"] in self.rows:
                r = self.rows[row["id"]]
                r["facets"]["status"] += labels(row["operating_status"])
                r["facets"]["type"] = labels(row["category"])
        for creature in read_json(self.root/"state/ecology/bestiary.json")["creatures"]:
            if creature["creature_id"] in self.rows:
                r = self.rows[creature["creature_id"]]
                if creature["named_companion"]:
                    r["sections"].append("companions")
                r["facets"]["type"] = labels(creature["record_kind"])
                if creature["species_ref"]:
                    r["facets"]["species"] = labels(creature["species_ref"])
        for person, view in personas(self.root).items():
            self.add("persona:"+person, person.title()+" permissions", ["player"], "state/theron-capabilities.json",
                     "GM comparison", view, persona=person)
        for journal in read_json(self.root/"state/quests/references.json"):
            if journal["key"] in self.rows:
                self.rows[journal["key"]]["facets"]["quest"] = [journal["status"]]
        for group, guide in GUIDES.items():
            path = f"docs/{guide}.md"
            self.add("guide:"+group, guide.replace("-", " ").title(), ["documentation", group], path, "reference")
        for key, path, groups in [
            ("checkpoint", "state/checkpoint.json", ["player", "calendar"]),
            ("questions", "state/open-verifications.md", ["continuity"]),
            ("handoff", "state/next-chat-handoff.md", ["sessions"]),
            ("authority", "governance/precedence.md", ["rules"]),
            ("persona", "state/theron-capabilities.json", ["player", "magic"]),
            ("academy", "state/dsi-finance-ledger.json", ["finances"]),
            ("accounts", "state/finance-ledger.json", ["finances"]),
        ]:
            self.add("source:"+key, key.title(), groups, path, "owner")
        for path in sorted((self.root/"changes/chronicles").glob("*.md")):
            self.add("history:"+path.stem, path.stem.replace("-", " "), ["history"], path.relative_to(self.root).as_posix(),
                     "chronicle", period=path.stem.split("-")[0])

    def _references(self, indexed):
        def read(path):
            return read_json(self.root/path)

        specs = [
            ("species", "ecology/bestiary", "species_evidence", "species_id", "name"),
            ("spells", "magic/spell-registry", "definitions", "spell_id", "canonical_name"),
            ("skills", "magic/progression-references", "tracks", "track_id", "label"),
            ("books", "magic/education-references", "books", "book_id", "title"),
            ("research", "magic/engineering-references", "authorities", "reference_id", "authority_id"),
            ("organizations", "magic/education-references", "institutions", "institution_id", "name"),
            ("inventory", "inventory/references", "references", "reference_id", "reference_id"),
            ("finances", "economy/references", "accounts", "account_id", "account_id"),
            ("travel", "travel/history-audit", None, "historical_journey_id", "historical_journey_id"),
            ("proposals", "quests/proposals", None, "proposal_id", "title"),
            ("proposals", "magic/proposal-catalog", "candidates", "candidate_id", "name"),
            ("proposals", "magic/proposal-catalog", "books", "sourcebook_id", "title"),
        ]
        for group, store, field, identity, name in specs:
            path = f"state/{store}.json"
            rows = read(path)
            for item in rows[field] if field else rows:
                key = item[identity]
                status = "inactive" if group == "proposals" else item.get("adoption_status") or item.get("status") or item.get("verification_status") or "reference"
                groups = [group]
                if group == "spells":
                    groups.append("magic")
                if group == "travel":
                    groups.append("history")
                if "storage" in item.get("panel", ""):
                    groups.append("storage")
                if group == "finances":
                    item = dict(item, reported_balance=reference_value(self.root, item["authoritative_balance_ref"]))
                self.add(group+":"+key, item[name] or key, groups, path, status, item, aliases=[key],
                         owner=item.get("owner_id"), rank=item.get("rank"), persona=item.get("player_personas"),
                         category=item.get("primary_discipline_id") or item.get("panel") or item.get("category") or field)
        for row in load_payload(self.root/SPECIES_REF)["lineages"]:
            self.add("lineage:"+row["id"], row["name"], ["species"], SPECIES_REF, row["canon_existence"],
                     row, aliases=row["aliases"], type="lineage")
        path = "state/theron-capabilities.json"
        for entry in read(path)["entries"]:
            self.add("ability:"+entry["id"], entry["id"].replace("-", " ").title(), ["skills"], path,
                     entry["certification"], entry, category=entry["topics"])
        for path in read("state/relationships/registry.json")["records"]:
            rel = read(path)
            self.add(rel["relationship_id"], " · ".join(rel["participants"]), ["relationships"], path,
                     rel["verification_status"], rel, relationship=rel["relationship_categories"], persona=rel["participants"])
        for key, data in history(self.root).items():
            path = indexed.get(data["owner"], {}).get("path", data["owner"])
            status = data.get("completion_status") or data.get("status") or "historical"
            self.add("contract:"+key, key, ["quests", "guilds"], path, status, data, quest=status)
        path = "entities/mechanics/duskiel-music-registry.md"
        for number, title in re.findall(r"^\| (\d+) \| ([^|]+) \|", (self.root/path).read_text(), re.M):
            self.add("song:"+number, title.strip(), ["songs"], path, "repertoire", {"song": title}, persona="duskiel")
        path = "entities/mechanics/business-financial-references.md"
        for ref in load_payload(self.root/path)["businesses"]:
            source = ref["source_ref"]
            row = next(b for b in load_payload(self.root/source)["businesses"] if b["id"] == ref["business_id"])
            self.add(row["id"], row.get("name") or row["display_label"] or row["id"], ["businesses"], source,
                     row["classification"], {"service": row, "finance": ref, "finance_owner": path},
                     owner=row.get("owner_id"), location=row["parent_location_id"], type=row["categories"])

    def search(self, section="", query="", *, exact=False, filters=None, offset=0, limit=30):
        require(0 <= offset and 1 <= limit <= 100 and set(filters or {}) <= FACETS, "invalid search")
        term = name_key(query)
        results = []
        for row in self.rows.values():
            if section and section not in row["sections"]:
                continue
            fields = row["facets"]
            if any(name_key(v) not in map(name_key, fields.get(k, ())) for k, v in (filters or {}).items()):
                continue
            names = [row["id"], row["title"], *row["aliases"]]
            if exact and query:
                if query in self.rows:
                    if row["id"] != query:
                        continue
                elif not term or term not in map(name_key, names):
                    continue
            elif term and not any(term in name_key(value) for value in names + sum(fields.values(), [])):
                continue
            results.append(row)
        results.sort(key=lambda r: (r["title"].casefold(), r["id"]))
        return dict(total=len(results), results=results[offset:offset+limit], offset=offset)

    def dossier(self, key):
        require(key in self.rows, "unknown or unavailable")
        row = self.rows[key]
        content = self.payloads.get(key)
        if content is None:
            require(self.gm, "owner only")
            path = repository_file(self.root, row["owner"], "campaign owner")
            if row["owner"].startswith(("entities/characters/", "entities/creatures/")):
                content = local_context(self.root, key)
                content["progression"] = progression_view(self.root, key, gm=True, audit=True)
                content["source_record"] = path.read_text()
            else:
                content = read_json(path) if path.suffix == ".json" else path.read_text()
        if key in self.atlas:
            content = {"atlas": self.atlas[key], "authority": content}
        return dict(row, content=content, missing="Unknown unless verified by the cited owner.")


def audit(root):
    lib = Library(root, gm=True)
    for path in {r["owner"] for r in lib.rows.values()}:
        repository_file(root, path, "campaign reference")
    return Counter(section for row in lib.rows.values() for section in row["sections"])
