"""Synthetic triage regressions for intact prewrite ZIP dependencies."""
import unittest
from blocker_triage import scan
import test_blocker_triage as fixtures
from r3r_recent_index_receipts import (MANIFEST as R3R, RECORDS, CATALOG_RECORDS,
                                       LATEST, CATALOG_AUTO, CATALOG_ENTRY)
from sota64_correction_receipts import MANIFEST as SOTA, SCOPES


class RequiredZipTests(unittest.TestCase):
    def fixture(self, manifest, path):
        f=fixtures.TriageTests();f.setUp()
        f.review['source']['manifest']=manifest
        f.bindings['a']['path']=path
        f.evidence['transactions']={path:f.tx}
        return f

    def codes(self, f):
        return {x['code'] for x in scan(f.review,f.bindings,f.evidence)['blockers']}

    def test_original_zip_missing_detected_for_every_required_path(self):
        scopes=[(R3R,p) for p,v in (RECORDS|CATALOG_RECORDS).items() if v[0] in (LATEST,CATALOG_AUTO)]
        scopes += [(SOTA,p) for p in SCOPES]
        for manifest,path in scopes:
            with self.subTest(path=path):
                f=self.fixture(manifest,path)
                self.assertIn('missing_historical_prewrite_zip_artifact',self.codes(f))
                f.tx['historical_prewrite_zip_artifact']={'bytes_base64':fixtures.b64(b'synthetic'),'sha256':fixtures.sha(b'synthetic'),'original_locator':'fixture'}
                self.assertNotIn('missing_historical_prewrite_zip_artifact',self.codes(f))
                f.tx['historical_prewrite_zip_artifact']['sha256']='0'*64
                self.assertIn('historical_prewrite_zip_artifact_pin_mismatch',self.codes(f))
                f.tx['historical_prewrite_zip_artifact']['bytes_base64']='!'
                self.assertIn('historical_prewrite_zip_artifact_invalid_bytes',self.codes(f))

    def test_unrelated_and_catalog_entry_paths_not_burdened(self):
        for p,v in CATALOG_RECORDS.items():
            if v[0]==CATALOG_ENTRY:
                self.assertNotIn('missing_historical_prewrite_zip_artifact',self.codes(self.fixture(R3R,p)))
        self.assertNotIn('missing_historical_prewrite_zip_artifact',self.codes(self.fixture(SOTA,'rules/demo.yml')))


if __name__=='__main__':
    unittest.main()
