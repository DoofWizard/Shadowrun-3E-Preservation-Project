"""Synthetic regression fixtures for the exact additional R3R edition labels."""
import copy
import unittest
from source_edition import (record_edition_matches, manifest_edition_matches,
                            RIGGER_SCOPE, RIGGER_ADDITIONAL_SCOPES)


class R3RScopeLabels(unittest.TestCase):
    def setUp(self):
        self.source = {'id': 'source.fanpro-10662', 'catalog': 'FanPro10662',
                       'publisher': 'FanPro', 'manifest': 'sources/manifests/Rigger3Revised.yml',
                       'edition': 'SR3', 'sha256': 'a' * 64}
        self.publication = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                            'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                            'source_pdf_sha256': self.source['sha256']}

    def record(self, scope):
        return {'source': self.source['id'], 'edition_scope': scope,
                'data': {'publication': copy.deepcopy(self.publication)}}

    def test_exact_labels(self):
        for scope in (RIGGER_SCOPE, *RIGGER_ADDITIONAL_SCOPES):
            with self.subTest(scope=scope):
                self.assertTrue(record_edition_matches(self.source, self.record(scope)))

    def test_complete_identity_required_for_additional_labels(self):
        for scope in RIGGER_ADDITIONAL_SCOPES:
            for key in self.publication:
                with self.subTest(scope=scope, key=key):
                    r = self.record(scope)
                    del r['data']['publication'][key]
                    self.assertFalse(record_edition_matches(self.source, r))
            self.assertFalse(record_edition_matches(self.source, {'source': self.source['id'],
                              'edition_scope': scope, 'data': {}}))

    def test_all_supplied_identity_fields_must_match(self):
        for scope in RIGGER_ADDITIONAL_SCOPES:
            for key in (*self.publication, 'source_id', 'original_file_sha256'):
                with self.subTest(scope=scope, key=key):
                    r = self.record(scope); r['data']['publication'][key] = 'wrong'
                    self.assertFalse(record_edition_matches(self.source, r))

    def test_no_substring_case_or_edition_inference(self):
        for scope in RIGGER_ADDITIONAL_SCOPES:
            for bad in (scope + ' / SR2', scope.lower(), scope + ' '):
                self.assertFalse(record_edition_matches(self.source, self.record(bad)))
            self.assertFalse(record_edition_matches({**self.source, 'edition': 'SR2'}, self.record(scope)))
            self.assertFalse(record_edition_matches(self.source, {**self.record(scope), 'source': 'source.r3'}))

    def test_original_scope_policy_preserved(self):
        r = {'source': self.source['id'], 'edition_scope': RIGGER_SCOPE, 'data': {}}
        self.assertTrue(record_edition_matches(self.source, r))
        r['data']['publication'] = {'publisher': 'FASA'}
        self.assertFalse(record_edition_matches(self.source, r))

    def test_manifest_still_requires_exact_source_identity(self):
        m = {'id': self.source['id'], 'catalog_number': 'FanPro10662',
             'publisher': 'FanPro', 'edition': 'Shadowrun Third Edition'}
        self.assertTrue(manifest_edition_matches(self.source, m))
        for key in m:
            self.assertFalse(manifest_edition_matches(self.source, {**m, key: 'wrong'}))


if __name__ == '__main__':
    unittest.main()
