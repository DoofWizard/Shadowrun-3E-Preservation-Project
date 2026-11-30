"""Synthetic tests for the original physical-only worksheet receipt schema."""
import base64
import copy
import json
import unittest

from inline_index_receipt import blob, digest, verify, verify_bytes
from validator import R3R_SHEET_SOURCE, R3R_SHEET_PATH, R3R_SHEET_LABEL, encoded


def artifact(raw):
    return {'original_locator': 'synthetic fixture', 'bytes_base64': base64.b64encode(raw).decode(),
            'sha256': digest(raw)}


class OptempoIndexTests(unittest.TestCase):
    def setUp(self):
        self.path = R3R_SHEET_SOURCE['manifest']
        self.commit, self.semantic, self.semantic_blob = 'a'*40, 'b'*40, 'c'*40
        self.confirm = {'protocol': 'sr3-gate/v1', 'status': 'verified',
                        'source': R3R_SHEET_SOURCE['id'], 'pdf_sha256': R3R_SHEET_SOURCE['sha256'],
                        'path': R3R_SHEET_PATH, 'record_id': 'rule.vehicles.r3-revised-optempo-record-sheet-conflict-pdf208',
                        'printed_pages': R3R_SHEET_LABEL, 'pdf_pages': '208', 'commit_sha': self.semantic,
                        'expected_blob_sha': self.semantic_blob, 'readback_blob_sha': self.semantic_blob,
                        'candidate_sha256': 'd'*64, 'immutable_sha256': 'e'*64}
        self.before = {'id': R3R_SHEET_SOURCE['id'], 'catalog_number': R3R_SHEET_SOURCE['catalog'],
                       'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro',
                       'source_pdf_sha256': R3R_SHEET_SOURCE['sha256'], 'verified_semantic_records': []}
        self.after = copy.deepcopy(self.before)
        self.entry = {'id': self.confirm['record_id'], 'path': self.confirm['path'], 'commit': self.semantic,
                      'blob': self.semantic_blob, 'range_printed': [], 'range_pdf': [208, 208],
                      'original_printed_pages': R3R_SHEET_LABEL, 'content_class': 'rule_exact', 'gate': 'verified',
                      'original_source_sha256': self.confirm['pdf_sha256'], 'contiguous_advance': False,
                      'baseline_sha256': 'f'*64, 'candidate_sha256': 'd'*64, 'immutable_sha256': 'e'*64}
        self.after['verified_semantic_records'].append(self.entry)
        self.receipt = {'status': 'indexed', 'path': self.path, 'commit': self.commit,
                        'registration_pointer': '/verified_semantic_records/0', 'historical_live_content_equal': True,
                        'exact_proposal_blob_match': True, 'semantic_commit': self.semantic,
                        'semantic_blob': self.semantic_blob, 'range_printed': [], 'range_pdf': [208, 208],
                        'global_pages_advanced': 0, 'utc': '2026-11-30T00:00:00Z'}
        self.transition = {'status': 'new_or_changed_verified_registration', 'index_commit': self.commit,
                           'index_parent': self.semantic, 'index_pointer': self.receipt['registration_pointer']}

    def inputs(self):
        old, new = encoded(self.before), encoded(self.after)
        r = {**self.receipt, 'blob': blob(new), 'manifest_sha256': digest(new), 'prior_blob': blob(old)}
        return old, new, json.dumps(r).encode()

    def check(self):
        old, new, r = self.inputs()
        return verify_bytes(r, new, self.path, self.commit, blob(new), blob(old),
                            semantic_commit=self.semantic, semantic_blob=self.semantic_blob, confirm=self.confirm)

    def production(self, **changes):
        old, new, r = self.inputs()
        class Git:
            def read(_, path, ref):
                return {self.commit: new, self.semantic: old}[ref]
        t = {'index_commit': self.commit, 'confirm': self.confirm, 'baseline_sha256': 'f'*64,
             'historical_index_receipt_artifact': artifact(r), 'historical_index_snapshot_artifact': artifact(new)}
        return verify(Git(), self.path, {**t, **changes}, self.transition)

    def test_positive(self):
        self.assertEqual(self.check()['schema'], 'r3r-optempo-physical-index-receipt/v1')
        self.assertFalse(self.production()['formal_acceptance'])

    def test_receipt_tampering(self):
        for k, v in [('range_printed', [206, 206]), ('range_pdf', [208.0, 208]), ('global_pages_advanced', False),
                     ('historical_live_content_equal', 1), ('exact_proposal_blob_match', False),
                     ('semantic_blob', '0'*40), ('registration_pointer', '/verified_semantic_records/00')]:
            with self.subTest(k=k):
                old = self.receipt[k]; self.receipt[k] = v
                with self.assertRaises(ValueError): self.check()
                self.receipt[k] = old

    def test_registration_tampering(self):
        for k, v in [('range_printed', [206, 206]), ('range_pdf', ['208', 208]), ('contiguous_advance', True),
                     ('candidate_sha256', '0'*64), ('original_printed_pages', '206'), ('content_class', 'equipment_stat')]:
            with self.subTest(k=k):
                old = self.entry[k]; self.entry[k] = v
                with self.assertRaises(ValueError): self.check()
                self.entry[k] = old

    def test_duplicate_registration(self):
        self.after['verified_semantic_records'].insert(0, copy.deepcopy(self.entry))
        self.receipt['registration_pointer'] = '/verified_semantic_records/1'
        with self.assertRaisesRegex(ValueError, 'registration_identity'): self.check()

    def test_unpinned_parent(self):
        _, new, r = self.inputs()
        with self.assertRaisesRegex(ValueError, 'external_pins'):
            verify_bytes(r, new, self.path, self.commit, blob(new), None,
                         semantic_commit=self.semantic, semantic_blob=self.semantic_blob, confirm=self.confirm)

    def test_missing_or_changed_confirm(self):
        self.confirm['pdf_pages'] = '207'
        with self.assertRaisesRegex(ValueError, 'confirm_identity'): self.check()

    def test_transition_pointer_mismatch(self):
        self.transition['index_pointer'] = '/verified_semantic_records/1'
        with self.assertRaisesRegex(ValueError, 'transition_pointer'): self.production()

    def test_non_append_transition(self):
        self.before['unrelated'] = True
        with self.assertRaisesRegex(ValueError, 'not_single_append'): self.production()

    def test_baseline_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'baseline_digest_mismatch'):
            self.production(baseline_sha256='0'*64)


if __name__ == '__main__':
    unittest.main()
