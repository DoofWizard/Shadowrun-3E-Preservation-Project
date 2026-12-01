"""Synthetic tests of the p68 index receipt; not original acceptance evidence."""
import copy
import json
import unittest

import yaml

from inline_index_receipt import blob, digest, verify_bytes

MANIFEST = 'sources/manifests/StateOfTheArt2064.yml'
PATH = 'rules/magic/sota64-adept-foci-p68.yml'
ID = 'rule.magic.sota64-adept-foci-p68'
SOURCE = 'source.fanpro-25004'
PDF = 'b74cb698dd52ae232883b7fab8b66f4986b6bb996f5982b370aee3a445d86758'
SEMANTIC = 'a' * 40
INDEX = 'b' * 40
POINTER = '/verified_semantic_records/0'


class FocusCandidateReceiptTests(unittest.TestCase):
    def setUp(self):
        self.semantic = yaml.safe_dump({'id': ID, 'source': SOURCE,
            'printed_pages': '68', 'pdf_pages': '69', 'content_class': ['rule_exact']}).encode()
        self.confirm = {'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': SOURCE,
            'pdf_sha256': PDF, 'path': PATH, 'record_id': ID, 'printed_pages': '68', 'pdf_pages': '69',
            'commit_sha': SEMANTIC, 'expected_blob_sha': blob(self.semantic),
            'readback_blob_sha': blob(self.semantic), 'candidate_sha256': digest(self.semantic)}
        self.entry = {'id': ID, 'path': PATH, 'commit': SEMANTIC, 'blob': blob(self.semantic),
            'gate': 'verified', 'content_class': 'rule_exact', 'range_printed': [68, 68],
            'range_pdf': [69, 69], 'contiguous_advance': False}
        self.doc = {'id': SOURCE, 'source_pdf_sha256': PDF, 'catalog_number': 'FanPro25004',
            'publisher': 'FanPro', 'edition': 'SR3', 'verified_semantic_records': [self.entry]}
        self.snapshot = yaml.safe_dump(self.doc).encode()
        self.receipt = {'commit': INDEX, 'blob': blob(self.snapshot), 'bytes': len(self.snapshot),
            'sha256': digest(self.snapshot), 'exact_connector_readback_equals_submitted_utf8': True,
            'live_readback_equals_submitted_utf8': True, 'independent_local_candidate_blob_matches': True,
            'note': ('Archived indexed-manifest.yml is exact locally authored index candidate '
                     'whose Git blob matches remote readback; no claim of separate raw connector manifest capture.')}

    def check(self, *, receipt=None, snapshot=None, confirm=None, semantic=None, pointer=POINTER):
        snapshot = self.snapshot if snapshot is None else snapshot
        return verify_bytes(json.dumps(self.receipt if receipt is None else receipt).encode(),
            snapshot, MANIFEST, INDEX, blob(snapshot), confirm=self.confirm if confirm is None else confirm,
            semantic_raw=self.semantic if semantic is None else semantic, index_pointer=pointer)

    def altered_snapshot(self, doc):
        raw = yaml.safe_dump(doc).encode()
        return raw, dict(self.receipt, blob=blob(raw), bytes=len(raw), sha256=digest(raw))

    def test_supported_receipt_is_not_formal_acceptance(self):
        result = self.check()
        self.assertEqual(result['schema'], 'sota64-focus-candidate-receipt/v1')
        self.assertIs(result['formal_acceptance'], False)
        self.assertIs(result['receipt_prior_blob_checked'], False)

    def test_false_or_nonboolean_readback_rejected(self):
        for flag in ('exact_connector_readback_equals_submitted_utf8',
                     'live_readback_equals_submitted_utf8', 'independent_local_candidate_blob_matches'):
            for bad in (False, 1, 'true'):
                with self.subTest(flag=flag, bad=bad), self.assertRaises(ValueError):
                    self.check(receipt=dict(self.receipt, **{flag: bad}))

    def test_note_cannot_claim_raw_capture(self):
        with self.assertRaises(ValueError):
            self.check(receipt=dict(self.receipt, note='Raw connector capture archived.'))

    def test_length_digest_and_blob_each_required(self):
        for bad in ({'bytes': len(self.snapshot)+1}, {'sha256': '0'*64}, {'blob': '0'*40}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(receipt=dict(self.receipt, **bad))

    def test_wrong_index_commit_rejected(self):
        with self.assertRaises(ValueError):
            self.check(receipt=dict(self.receipt, commit='c'*40))

    def test_wrong_source_or_record_rejected(self):
        for bad in ({'source': 'source.other'}, {'path': 'rules/magic/other.yml'},
                    {'pdf_sha256': '0'*64}, {'printed_pages': '69'}, {'status': 'preflighted'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(confirm=dict(self.confirm, **bad))

    def test_semantic_bytes_rejected(self):
        with self.assertRaises(ValueError):
            self.check(semantic=self.semantic+b'\n')

    def test_candidate_hash_rejected(self):
        with self.assertRaises(ValueError):
            self.check(confirm=dict(self.confirm, candidate_sha256='0'*64))

    def test_wrong_pointer_rejected(self):
        with self.assertRaises(ValueError):
            self.check(pointer='/verified_semantic_records/00')

    def test_duplicate_registration_rejected_even_with_matching_snapshot_pin(self):
        doc = copy.deepcopy(self.doc)
        doc['verified_semantic_records'].append(dict(self.entry))
        raw, receipt = self.altered_snapshot(doc)
        with self.assertRaises(ValueError):
            self.check(snapshot=raw, receipt=receipt)

    def test_changed_registration_rejected_even_with_matching_snapshot_pin(self):
        for bad in ({'contiguous_advance': True}, {'range_pdf': [68, 68]}, {'blob': '0'*40}):
            doc = copy.deepcopy(self.doc)
            doc['verified_semantic_records'][0].update(bad)
            raw, receipt = self.altered_snapshot(doc)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(snapshot=raw, receipt=receipt)

    def test_wrong_edition_rejected_even_with_matching_snapshot_pin(self):
        doc = dict(self.doc, edition='SR2')
        raw, receipt = self.altered_snapshot(doc)
        with self.assertRaises(ValueError):
            self.check(snapshot=raw, receipt=receipt)


if __name__ == '__main__':
    unittest.main()
