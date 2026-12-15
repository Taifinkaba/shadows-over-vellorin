from case_support import isolated_case
"""Regression tests mutate disposable copies; campaign files are never edited."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

from scripts.validate import ValidationError, copper, frontmatter, validate

ROOT = Path(__file__).resolve().parents[1]
THERON = "entities/characters/theron-ashvale.md"
VAELTHARION = "entities/creatures/vaeltharion.md"
SOURCE = "archive/legacy-modules/codex/02-system-2-character-inventory-mechanics-ledger.md"


class RepositoryValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="vellorin-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('entities', 'archive', 'state', 'changes', 'docs', 'governance'):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy2(ROOT / "index.json", self.root / "index.json")
        if self.__class__ is RepositoryValidationTests:
            shutil.copy2(ROOT / "tests/fixtures/day117-events.json", self.root / "state/events/registry.json")
            shutil.copy2(ROOT / "archive/checkpoints/year847-day153-2205.json", self.root / "state/checkpoint.json")
            historical = json.loads((ROOT / "archive/checkpoints/year847-day153-entity-values.json").read_text())
            for ident, values in historical.items():
                path = next((self.root / "entities").rglob(ident + ".md"))
                meta = frontmatter(path)
                body = path.read_text().split("---", 2)[2]
                meta["checkpoint_values"] = values
                path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---" + body)


    def json_edit(self, path, change):
        p = self.root / path
        data = json.loads(p.read_text())
        change(data)
        p.write_text(json.dumps(data))

    def metadata_edit(self, path, change):
        p = self.root / path
        data = frontmatter(p)
        body = p.read_text().split("---", 2)[2]
        change(data)
        p.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---" + body)

    def fails(self, fragment):
        with self.assertRaisesRegex(ValidationError, fragment):
            validate(self.root)


    def test_causality_and_continuity_1(self):
        with self.subTest(case='test_date_time_location_must_match_entity'), isolated_case(self):
            state = json.loads((self.root / "state/checkpoint.json").read_text())
            for field, value in (("date", "Year 847 Day 47"), ("time", "09:16"), ("location", "Elsewhere")):
                with self.subTest(field=field):
                    changed = dict(state); changed[field] = value
                    (self.root / "state/checkpoint.json").write_text(json.dumps(changed))
                    self.fails("checkpoint/entity mismatch")
        with self.subTest(case='test_entity_stat_change_must_match_checkpoint'), isolated_case(self):
            self.metadata_edit(THERON, lambda x: x["checkpoint_values"].update({"theron.hp": 99}))
            self.fails("checkpoint/entity mismatch")
        with self.subTest(case='test_entity_chain_change_must_match_checkpoint'), isolated_case(self):
            self.metadata_edit(VAELTHARION, lambda x: x["checkpoint_values"].update({"world.vaeltharion_chains_attached": 1}))
            self.fails("checkpoint/entity mismatch")
        with self.subTest(case='test_missing_checkpoint_fact_in_entity'), isolated_case(self):
            self.metadata_edit(THERON, lambda x: x["checkpoint_values"].pop("theron.hp"))
            self.fails("checkpoint_values: expected keys")
        with self.subTest(case='test_checkpoint_schema_rejects_unversioned_and_wrong_version'), isolated_case(self):
            original = json.loads((self.root / "state/checkpoint.json").read_text())
            for value in (None, 1, True, 5):
                changed = dict(original)
                if value is None: changed.pop("schema_version")
                else: changed["schema_version"] = value
                (self.root / "state/checkpoint.json").write_text(json.dumps(changed))
                self.fails("expected keys|unsupported schema_version")

    def test_continuity_and_contracts_and_schema_2(self):
        with self.subTest(case='test_current_snapshot_matches_handoff_totals'), isolated_case(self):
            state = json.loads((self.root / "state/checkpoint.json").read_text())
            self.assertEqual((state["date"],state["time"]), ("Year 847 Day 153","22:05"))
            self.assertEqual(state["theron"]["mp"],337)
            self.assertEqual(sum(state["context"]["recent_mp_costs"].values()),63)
            self.assertEqual(copper(state["money"]["total_gp_sp"]),55500)
            self.assertEqual(state["world"], {"vaeltharion_chains_attached":0,"protective_anchors_retained":7})
            self.assertEqual(state["context"]["companions_present"], ["nyx-thorne","shade"])
        with self.subTest(case='test_repository_passes'), isolated_case(self):
            self.assertIn("checkpoint valid", validate(self.root))
        with self.subTest(case='test_missing_archive_module_not_cited_by_entities'), isolated_case(self):
            (self.root / "archive/legacy-modules/people/01-reading-key-and-canon-policy.md").unlink()
            self.fails("missing file")
        with self.subTest(case='test_wrong_currency_total'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(total_gp_sp="0gp"))
            self.fails("currency total differs")
        with self.subTest(case='test_equivalent_integer_currency_forms_pass'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(total_gp_sp="55500cp"))
            self.assertIn("checkpoint valid", validate(self.root))

    def test_contracts_and_schema_3(self):
        with self.subTest(case='test_every_theron_stat_must_match_entity'), isolated_case(self):
            state = json.loads((self.root / "state/checkpoint.json").read_text())
            for field in state["theron"]:
                with self.subTest(field=field):
                    value = "S" if field == "rank" else state["theron"][field] + (-1 if field in {"hp", "mp"} else 1)
                    changed = json.loads(json.dumps(state)); changed["theron"][field] = value
                    if field == "mp": changed["context"]["mp_before_recent_casts"] -= 1
                    (self.root / "state/checkpoint.json").write_text(json.dumps(changed))
                    self.fails("checkpoint/entity mismatch")
            (self.root / "state/checkpoint.json").write_text(json.dumps(state))
        with self.subTest(case='test_chain_and_anchor_counts_must_match_entity'), isolated_case(self):
            state = json.loads((self.root / "state/checkpoint.json").read_text())
            for field in state["world"]:
                with self.subTest(field=field):
                    changed = json.loads(json.dumps(state)); changed["world"][field] += 1
                    (self.root / "state/checkpoint.json").write_text(json.dumps(changed))
                    self.fails("checkpoint/entity mismatch: vaeltharion")
        with self.subTest(case='test_required_frontmatter_fields'), isolated_case(self):
            original = (self.root / THERON).read_text()
            for field in ("id", "type", "status", "visibility", "source_refs"):
                with self.subTest(field=field):
                    (self.root / THERON).write_text(original)
                    self.metadata_edit(THERON, lambda x: x.pop(field))
                    self.fails("required frontmatter fields")
        with self.subTest(case='test_metadata_wrong_types'), isolated_case(self):
            original = (self.root / THERON).read_text()
            for field, value in (("id", 7), ("type", []), ("status", True), ("visibility", None), ("source_refs", SOURCE)):
                with self.subTest(field=field):
                    (self.root / THERON).write_text(original)
                    self.metadata_edit(THERON, lambda x: x.update({field: value}))
                    self.fails("expected a nonempty string|source_refs must be")
        with self.subTest(case='test_metadata_invalid_values'), isolated_case(self):
            original = (self.root / THERON).read_text()
            for field, value in (("type", "unknown"), ("status", "unknown"), ("visibility", "public"), ("id", "UPPER CASE")):
                with self.subTest(field=field):
                    (self.root / THERON).write_text(original)
                    self.metadata_edit(THERON, lambda x: x.update({field: value}))
                    self.fails("invalid")

    def test_contracts_and_schema_4(self):
        with self.subTest(case='test_invalid_yaml'), isolated_case(self):
            p = self.root / THERON; p.write_text("---\nid: [\n---\n")
            self.fails("invalid YAML")
        with self.subTest(case='test_unsafe_yaml_tag'), isolated_case(self):
            p = self.root / THERON; p.write_text("---\n!!python/object:builtins.object {}\n---\n")
            self.fails("invalid YAML")
        with self.subTest(case='test_body_metadata_cannot_replace_frontmatter'), isolated_case(self):
            p = self.root / THERON
            p.write_text(p.read_text().replace("id: theron-ashvale\n", "", 1) + "\nid: theron-ashvale\n")
            self.fails("required frontmatter fields")
        with self.subTest(case='test_symlink_escape'), isolated_case(self):
            (self.root / "escape.md").symlink_to(ROOT / SOURCE)
            self.metadata_edit(THERON, lambda x: x.update(source_refs=["escape.md"]))
            self.fails("path escapes repository")
        with self.subTest(case='test_boolean_is_not_an_integer_stat'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["theron"].update(hp=True))
            self.fails("expected an integer")

    def test_contracts_and_schema_and_identity_5(self):
        with self.subTest(case='test_optimized_python_still_rejects_bad_state'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["theron"].update(hp=-1))
            result = subprocess.run([sys.executable, "-O", str(ROOT / "scripts/validate.py"), "--root", str(self.root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("ERROR:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        with self.subTest(case='test_academy_cannot_be_marked_as_pooled'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["context"]["academy"].update(included_in_party_total=True))
            self.fails("academy funds must remain separate")
        with self.subTest(case='test_old_personal_accounts_cannot_be_reintroduced'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(garrick_gp_sp="95gp 8sp"))
            self.fails("checkpoint.money: expected keys")
        with self.subTest(case='test_missing_indexed_entity'), isolated_case(self):
            (self.root / THERON).unlink()
            self.fails("missing file")
        with self.subTest(case='test_unindexed_entity'), isolated_case(self):
            shutil.copy2(self.root / THERON, self.root / "entities/characters/orphan.md")
            self.fails("unindexed=.*orphan")

    def test_identity_6(self):
        with self.subTest(case='test_duplicate_id'), isolated_case(self):
            self.json_edit("index.json", lambda x: x["entries"].append(dict(x["entries"][0])))
            self.fails("duplicate entity ID")
        with self.subTest(case='test_duplicate_path'), isolated_case(self):
            def change(x):
                entry = dict(x["entries"][0]); entry["id"] = "different-id"
                x["entries"].append(entry)
            self.json_edit("index.json", change)
            self.fails("duplicate entity path")
        with self.subTest(case='test_missing_archive_source_original'), isolated_case(self):
            (self.root / "archive/Shadows_Over_Vellorin_World_Bible_v1.md").unlink()
            self.fails("archive module.source: missing file")
        with self.subTest(case='test_unindexed_archive_module'), isolated_case(self):
            (self.root / "archive/legacy-modules/orphan.md").write_text("Historical evidence")
            self.fails("archive/index coverage mismatch")
        with self.subTest(case='test_missing_archive_index'), isolated_case(self):
            (self.root / "archive/legacy-index.json").unlink()
            self.fails("index.archive_index: missing file")

    def test_identity_7(self):
        with self.subTest(case='test_duplicate_archive_path'), isolated_case(self):
            self.json_edit("archive/legacy-index.json", lambda x: x["modules"].append(x["modules"][0]))
            self.fails("duplicate module path")
        with self.subTest(case='test_deleting_authoritative_entity_and_its_index_entry'), isolated_case(self):
            path = "entities/mechanics/party-finances.md"
            (self.root / path).unlink()
            self.json_edit("index.json", lambda x: x.update(entries=[e for e in x["entries"] if e["path"] != path]))
            # New explicit finance provenance may reject the missing owner before
            # snapshot ownership validation; either diagnostic must still reject it.
            self.fails("missing authoritative snapshot entity|source_refs: missing file entities/mechanics/party-finances.md")
        with self.subTest(case='test_metadata_index_mismatch'), isolated_case(self):
            self.metadata_edit(THERON, lambda x: x.update(status="last-verified"))
            self.fails("metadata mismatch status")
        with self.subTest(case='test_duplicate_yaml_keys'), isolated_case(self):
            p = self.root / THERON
            p.write_text(p.read_text().replace("id: theron-ashvale", "id: theron-ashvale\nid: theron-ashvale"))
            self.fails("duplicate YAML key")
        with self.subTest(case='test_both_yaml_quote_styles_pass'), isolated_case(self):
            p = self.root / THERON; original = p.read_text()
            for quote in ("'", '"'):
                with self.subTest(quote=quote):
                    p.write_text(original.replace(SOURCE, f"{quote}{SOURCE}{quote}"))
                    self.assertIn("checkpoint valid", validate(self.root))

    def test_identity_8(self):
        with self.subTest(case='test_missing_source_with_both_yaml_quote_styles_fails'), isolated_case(self):
            p = self.root / THERON; original = p.read_text()
            for quote in ("'", '"'):
                with self.subTest(quote=quote):
                    p.write_text(original.replace(SOURCE, f"{quote}missing.md{quote}"))
                    self.fails("missing file missing.md")
        with self.subTest(case='test_source_path_escape'), isolated_case(self):
            self.metadata_edit(THERON, lambda x: x.update(source_refs=["../outside.md"]))
            self.fails("normalized repository-relative path")
        with self.subTest(case='test_absolute_source_path'), isolated_case(self):
            self.metadata_edit(THERON, lambda x: x.update(source_refs=[str(ROOT / SOURCE)]))
            self.fails("normalized repository-relative path")
        with self.subTest(case='test_empty_or_nonstring_sources'), isolated_case(self):
            original = (self.root / THERON).read_text()
            for refs in ([], [1], [None], [""]):
                with self.subTest(refs=refs):
                    (self.root / THERON).write_text(original)
                    self.metadata_edit(THERON, lambda x: x.update(source_refs=refs))
                    self.fails("source_refs")
        with self.subTest(case='test_duplicate_json_keys'), isolated_case(self):
            p = self.root / "state/checkpoint.json"
            p.write_text(p.read_text().replace('"hp": 100', '"hp": 100, "hp": 99'))
            self.fails("duplicate JSON key")

    def test_identity_and_resources_9(self):
        with self.subTest(case='test_context_entity_references_must_resolve'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["context"]["companions_present"].append("invented-companion"))
            self.fails("unknown companion/role entity")
        with self.subTest(case='test_checkpoint_source_cannot_be_missing'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x.update(source="missing.md"))
            self.fails("checkpoint.source: missing file")
        with self.subTest(case='test_custody_funds_cannot_be_added_to_spendable_total'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(total_gp_sp="593gp 2sp"))
            self.fails("currency total differs")
        with self.subTest(case='test_balanced_but_changed_central_money'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(central_gp_sp="307gp", total_gp_sp="554gp"))
            self.fails("checkpoint/entity mismatch: party-finances money")
        with self.subTest(case='test_balanced_but_changed_reserve'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["money"].update(reserve_gp_sp="156gp 2sp", total_gp_sp="556gp"))
            self.fails("checkpoint/entity mismatch: party-finances money")

    def test_resources_10(self):
        with self.subTest(case='test_hp_and_mp_bounds'), isolated_case(self):
            state = json.loads((self.root / "state/checkpoint.json").read_text())
            for field, value in (("hp", -1), ("hp", 101), ("mp", 401)):
                with self.subTest(field=field, value=value):
                    changed = json.loads(json.dumps(state)); changed["theron"][field] = value
                    (self.root / "state/checkpoint.json").write_text(json.dumps(changed))
                    self.fails("integer|exceeds maximum")
        with self.subTest(case='test_mana_cannot_restore_without_reconciled_expenditure'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["theron"].update(mp=400))
            self.fails("recent MP expenditure")
        with self.subTest(case='test_omitted_spell_cost_fails_mana_reconciliation'), isolated_case(self):
            self.json_edit("state/checkpoint.json", lambda x: x["context"]["recent_mp_costs"].pop("Shadow Mantle"))
            self.fails("recent MP expenditure")
        with self.subTest(case='test_academy_cash_or_deposit_cannot_inflate_total'), isolated_case(self):
            for extra in (34, 15, 49):
                self.json_edit("state/checkpoint.json", lambda x: x["money"].update(total_gp_sp=f"{555+extra}gp"))
                self.fails("currency total differs")
        with self.subTest(case='test_core_and_new_spell_costs_are_preserved'), isolated_case(self):
            text = (self.root / "entities/mechanics/theron-spells.md").read_text()
            # This fixture replays a historical checkpoint. Current staff tariffs
            # are checked against the separate Confluence registry.
            historical = text.rsplit("## Earlier and standing records", 1)[-1]
            costs = {}
            for line in historical.splitlines():
                cells = [cell.strip() for cell in line.split("|")[1:-1]]
                for i in range(0, len(cells)-1, 2):
                    if cells[i+1].isdigit(): costs[cells[i]] = int(cells[i+1])
            expected = {
                "Frost Lance":6,"Umbral Bolt":7,"Rune Barrier":9,"Minor Restoration":11,
                "Spatial Step":9,"Runic Edge":6,"Ward Sense":5,"Mental Probe":13,"Mental Link":9,
                "Controlled Memory Resonance":11,"Mirror Mind":6,"Vital Resonance":14,
                "Arcane Disruption":11,"Communication Spoof":7,"Extended Spatial Transfer":21,
                "Greater Rune Barrier":28,"Veiled Memory Trace":13,"Perceptual Interception":7,
                "Dreamfall Mastered":21,"Oath Sight":8,"Frost Veil":11,"Umbral Murmur":9,
                "Glacial Step":12,"Rime Snare":14,"Shadow Mantle":16,"Phantom Procession":18}
            self.assertEqual(costs,expected)
            self.assertEqual({k:costs[k] for k in json.loads((self.root / "state/checkpoint.json").read_text())["context"]["recent_mp_costs"]},
                             json.loads((self.root / "state/checkpoint.json").read_text())["context"]["recent_mp_costs"])


class CurrentCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="vellorin-current-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('entities', 'archive', 'state', 'changes', 'docs', 'governance'):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy2(ROOT / "index.json", self.root / "index.json")

        shutil.copy2(ROOT / "tests/fixtures/day117-events.json", self.root / "state/events/registry.json")
        shutil.copy2(ROOT / "archive/checkpoints/year847-day472-1610.json", self.root / "state/checkpoint.json")
        historical = json.loads((ROOT / "archive/checkpoints/year847-day472-entity-values.json").read_text())
        for ident, values in historical.items():
            path = next((self.root / "entities").rglob(ident + ".md"))
            meta = frontmatter(path)
            body = path.read_text().split("---", 2)[2]
            meta["checkpoint_values"] = values
            path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---" + body)

    def change(self, edit):
        p = self.root / "state/checkpoint.json"
        state = json.loads(p.read_text()); edit(state)
        p.write_text(json.dumps(state))


    def test_continuity_and_contracts_and_schema_and_resources_1(self):
        with self.subTest(case='test_current_checkpoint'), isolated_case(self):
            self.assertIn("checkpoint valid", validate(self.root))
            s = json.loads((self.root / "state/checkpoint.json").read_text())
            self.assertEqual((s["schema_version"], s["date"], s["time"], s["status"]), (3, "Year 847 Day 472", "16:10", "ENDED"))
            self.assertEqual((s["theron"]["defense"], s["resources"]["equipped_defense"], s["theron"]["mp"]), (46, 49, 312))
            self.assertEqual(copper(s["money"]["total_gp_sp"]), 67390)
            self.assertEqual(copper(s["money"]["excluded_lyanna_gp_sp"]), 1260)
            self.assertIsNone(s["context"]["mp_before_recent_casts"])
        with self.subTest(case='test_locks_preserved'), isolated_case(self):
            self.change(lambda s: s["resources"].update(chronos_eye_locked=False))
            with self.assertRaisesRegex(ValidationError, "must remain locked"):
                validate(self.root)
        with self.subTest(case='test_no_fake_account_allocation'), isolated_case(self):
            self.change(lambda s: s["money"].update(central_gp_sp="552gp 8sp"))
            with self.assertRaisesRegex(ValidationError, "expected keys"):
                validate(self.root)
        with self.subTest(case='test_base_and_equipped_defense_separate'), isolated_case(self):
            self.change(lambda s: s["theron"].update(defense=49))
            with self.assertRaisesRegex(ValidationError, "equipped Defense"):
                validate(self.root)
        with self.subTest(case='test_final_cash_reconciliation'), isolated_case(self):
            self.change(lambda s: s["money"].update(total_gp_sp="686gp 5sp"))
            with self.assertRaisesRegex(ValidationError, "currency total differs"):
                validate(self.root)

    def test_resources_2(self):
        with self.subTest(case='test_known_components_cannot_exceed_total'), isolated_case(self):
            self.change(lambda s: s["money"].update(blackscale_private_gp_sp="700gp"))
            with self.assertRaisesRegex(ValidationError, "components exceed"):
                validate(self.root)
        with self.subTest(case='test_no_invented_mana_log'), isolated_case(self):
            self.change(lambda s: s["context"].update(recent_mp_costs={"Invented release": 88}, mp_before_recent_casts=400))
            with self.assertRaisesRegex(ValidationError, "unverified"):
                validate(self.root)
        with self.subTest(case='test_finite_staff_mana'), isolated_case(self):
            self.change(lambda s: s["resources"].update(staff_mp=181))
            with self.assertRaisesRegex(ValidationError, "mana exceeds"):
                validate(self.root)
        with self.subTest(case='test_current_mp_must_match_entity'), isolated_case(self):
            self.change(lambda s: s["theron"].update(mp=400))
            with self.assertRaisesRegex(ValidationError, "checkpoint/entity mismatch"):
                validate(self.root)


class CurrencyTests(unittest.TestCase):


    def test_contracts_and_schema_1(self):
        with self.subTest(case='test_exact_integer_conversion'), isolated_case(self):
            self.assertEqual(copper("495gp 2sp"), 49520)
            self.assertEqual(copper("38 gp 2 sp"), 3820)
            self.assertEqual(copper("1gp 2sp 3cp"), 123)
            self.assertEqual(copper("0cp"), 0)
            self.assertEqual(copper("9007199254740993gp"), 900719925474099300)
        with self.subTest(case='test_invalid_currency_rejected'), isolated_case(self):
            for value in ("", "1.5gp", "-1gp", "1gp garbage", "1gp 2gp", "gold", 1.5, True):
                with self.subTest(value=value), self.assertRaises(ValidationError):
                    copper(value)


if __name__ == "__main__":
    unittest.main()
