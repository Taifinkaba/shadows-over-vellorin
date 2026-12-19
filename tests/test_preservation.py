"""One whole-campaign fingerprint check instead of repeated copies per subsystem."""
import hashlib
import json
from pathlib import Path
import re
import unittest
from snapshot_helpers import SESSION4_REVISIONS, PROGRESSION_REVISIONS, SESSION3_REVISIONS, RELEASE_REVISIONS, TRAVEL_REVISIONS, QUEST_REVISIONS, GUILD_REVISIONS, UNDERWORLD_REVISIONS, FACTION_REVISIONS, RELIGION_REVISIONS, MYTHOLOGY_REVISIONS, ECOLOGY_REVISIONS, ADVANCED_MAGIC_REVISIONS, MAGIC_ENGINEERING_REVISIONS, MAGIC_EDUCATION_REVISIONS, MAGIC_PROGRESSION_REVISIONS, SPELL_REGISTRY_REVISIONS, MAGIC_TAXONOMY_REVISIONS, INVENTORY_REVISIONS, ECONOMY_REVISIONS, COMBAT_REVISIONS, AGENCY_REVISIONS, CULTURE_REVISIONS, NAMING_REVISIONS, SHARED_EVENT_REVISIONS, ARTWORK_ADOPTION_REVISIONS, ARTWORK_REVISIONS, POPULATION_COMPLETION_REVISIONS, ADOPTION_REVISIONS, COMPLETION_REVISIONS, POPULATION_REVISIONS, VLCS_REVISIONS, MASK_REVISIONS, VLRS_REVISIONS, HIDDEN_TREASURES_REVISIONS, WANDERING_BARD_REVISIONS, ETERNAL_LEGACY_REVISIONS, DRAGON_OVERHAUL_REVISIONS, YEAR853_HOLLOW_VEIL_REVISIONS, WESTBRIDGE_REVISIONS, DAY52_CLEANUP_REVISIONS, HISTORICAL_LINK_REVISIONS, CHARACTER_ENRICHMENT_REVISIONS, COMPLETE_CHARACTER_DESIGN_REVISIONS, DAY145_REVISIONS, CONFLUENCE_REVISIONS, BEYOND_REVISIONS, WORLDROOT_REVISIONS, YEAR852_CLOSE_REVISIONS, TWIN_SWORD_REVISIONS, DRAGON_REFERENCE_REVISIONS, YEAR852_REVISED_AUTHORITIES, CHARACTER_SHEET_REVISIONS, DAY196_REVISED_AUTHORITIES, SUNCREST262_REVISED_AUTHORITIES, YEAR851_REVISED_AUTHORITIES

ROOT=Path(__file__).resolve().parents[1]


class PreservationTests(unittest.TestCase):
    def test_all_current_owner_fingerprints(self):
        expected={}
        for fixture in sorted((ROOT/'tests/fixtures').glob('*.json')):
            d=json.loads(fixture.read_text())
            def collect(value):
                if not isinstance(value,dict):return
                for key,row in value.items():
                    if key in ('sha256','protected_sha256','historical_sha256','unchanged_sha256') and isinstance(row,dict):
                        for path,digest in row.items():
                            if isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest):
                                self.assertTrue(path not in expected or expected[path]==digest, path+' inconsistent fixture fingerprints')
                                expected[path]=digest
                    elif fixture.name.startswith('phase2-') and isinstance(row,dict) and 'after_sha256' in row and '/' in key:
                        self.assertTrue(key not in expected or expected[key]==row['after_sha256'],key)
                        expected[key]=row['after_sha256']
                    else:collect(row)
            collect(d)
        self.assertGreater(len(expected),300)
        for revisions in (DAY196_REVISED_AUTHORITIES, SUNCREST262_REVISED_AUTHORITIES, CHARACTER_SHEET_REVISIONS, YEAR851_REVISED_AUTHORITIES, YEAR852_REVISED_AUTHORITIES, DRAGON_REFERENCE_REVISIONS, TWIN_SWORD_REVISIONS, YEAR852_CLOSE_REVISIONS, YEAR853_HOLLOW_VEIL_REVISIONS, WESTBRIDGE_REVISIONS, DAY52_CLEANUP_REVISIONS, HISTORICAL_LINK_REVISIONS, CHARACTER_ENRICHMENT_REVISIONS, COMPLETE_CHARACTER_DESIGN_REVISIONS, DAY145_REVISIONS, CONFLUENCE_REVISIONS, BEYOND_REVISIONS, WORLDROOT_REVISIONS, DRAGON_OVERHAUL_REVISIONS, ETERNAL_LEGACY_REVISIONS, WANDERING_BARD_REVISIONS, HIDDEN_TREASURES_REVISIONS, VLRS_REVISIONS, MASK_REVISIONS, VLCS_REVISIONS, POPULATION_REVISIONS, COMPLETION_REVISIONS, ADOPTION_REVISIONS, POPULATION_COMPLETION_REVISIONS, ARTWORK_REVISIONS, ARTWORK_ADOPTION_REVISIONS, SHARED_EVENT_REVISIONS, NAMING_REVISIONS, CULTURE_REVISIONS, AGENCY_REVISIONS, COMBAT_REVISIONS, ECONOMY_REVISIONS, INVENTORY_REVISIONS, MAGIC_TAXONOMY_REVISIONS, SPELL_REGISTRY_REVISIONS, MAGIC_PROGRESSION_REVISIONS, MAGIC_EDUCATION_REVISIONS, MAGIC_ENGINEERING_REVISIONS, ADVANCED_MAGIC_REVISIONS, ECOLOGY_REVISIONS, MYTHOLOGY_REVISIONS, RELIGION_REVISIONS, FACTION_REVISIONS, UNDERWORLD_REVISIONS, GUILD_REVISIONS, QUEST_REVISIONS, TRAVEL_REVISIONS, RELEASE_REVISIONS, SESSION3_REVISIONS, PROGRESSION_REVISIONS, SESSION4_REVISIONS):
            for path, revision in revisions.items():
                if path in expected:
                    self.assertEqual(expected[path], revision['before_sha256'], path)
                expected[path] = revision['after_sha256']
        for path,digest in expected.items():
            with self.subTest(path=path):self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)

    def test_original_autonomy_payloads_and_revision_evidence(self):
        f=json.loads((ROOT/'tests/fixtures/phase2-07-preservation.json').read_text())
        for path,old in f['legacy_autonomy_payloads'].items():
            with self.subTest(path=path):
                d=json.loads(re.search(r'```json\n(.*?)\n```',(ROOT/path).read_text(),re.S)[1])
                d.pop('autonomy_design',None);d.pop('approved_autonomy_design',None);self.assertEqual(d,old)
                r=f['authorized_owner_revisions'][path];self.assertNotEqual(r['before_sha256'],r['after_sha256'])

    def test_no_historical_evidence_removed(self):
        f=json.loads((ROOT/'tests/fixtures/phase2-07-preservation.json').read_text())
        for path in f['unchanged_sha256']:
            with self.subTest(path=path):self.assertTrue((ROOT/path).is_file())
        self.assertEqual(len(f['authorized_owner_revisions']),6)
        self.assertTrue(any(p.startswith('archive/') for p in f['unchanged_sha256']))
