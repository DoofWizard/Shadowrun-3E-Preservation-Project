"""Adversarial tests of the narrow FASA7125 framework receipt adapter."""
import copy
import json
import unittest

from corporate_download_index_receipts import MANIFEST, SOURCE, SOURCE_SHA, RECORD, PATH, SCOPES, QUALIFIER_KEY, QUALIFIER_METHOD, adapt, sha, blob
from validator import parse


class CorporateDownloadIndexReceipts(unittest.TestCase):
    def setUp(self):
        self.semantic = b'fixture record bytes\n'
        self.confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE,
                            pdf_sha256=SOURCE_SHA, record_id=RECORD, path=PATH,
                            printed_pages='5-30', pdf_pages='6-33', commit_sha='a'*40,
                            expected_blob_sha=blob(self.semantic), readback_blob_sha=blob(self.semantic),
                            candidate_sha256=sha(self.semantic), immutable_sha256='b'*64)
        self.key = next(iter(SCOPES))
        printed, pdf = SCOPES[self.key]
        self.doc = dict(id=SOURCE, catalog_number='FASA7125', publisher='FASA', edition='SR3',
                        source_pdf_sha256=SOURCE_SHA, physical_pdf_pages=151)
        self.doc[self.key] = dict(record=RECORD, path=PATH, source=SOURCE, source_pdf_sha256=SOURCE_SHA,
                                  actual_verify_source='source_pdf_hash_verified', confirmation='verified',
                                  semantic_commit=self.confirm['commit_sha'], semantic_blob=blob(self.semantic),
                                  candidate_sha256=sha(self.semantic), immutable_sha256='b'*64,
                                  printed=printed, pdf=pdf, new_global_contiguous_pages=0,
                                  exact_verified_input_manifest_blob='d'*40, prior_blob='e'*40,
                                  prewrite_archive_sha256='f'*64, corrected_campaign_condition_groups=['fixture'],
                                  disposition='synthetic fixture')

    def receipt(self, doc=None):
        raw = json.dumps(self.doc if doc is None else doc).encode()
        return dict(semantic_commit=self.confirm['commit_sha'], semantic_blob=blob(self.semantic),
                    semantic_readback_bytes=len(self.semantic), index_commit='c'*40, index_blob=blob(raw),
                    index_readback_bytes=len(raw), actual_readback_exact=True, index_sha256=sha(raw)), raw

    def check(self, receipt, snapshot, confirm=None, path=MANIFEST, semantic=None):
        return adapt(receipt, snapshot, path, self.confirm if confirm is None else confirm,
                     parse=parse, semantic_bytes=self.semantic if semantic is None else semantic)

    def test_positive_all_scopes(self):
        for key, (printed, pdf) in SCOPES.items():
            doc = copy.deepcopy(self.doc)
            entry = doc.pop(self.key)
            entry.update(printed=printed, pdf=pdf)
            if key.endswith('governance_correction_2026_11_29'):
                entry['corrected_attribution'] = 'fixture'
            doc[key] = entry
            r, raw = self.receipt(doc)
            if key == QUALIFIER_KEY:
                r['method'] = QUALIFIER_METHOD
            self.assertEqual(self.check(r, raw)[-1], 'cd-framework-index-receipt/v1')

    def test_qualifier_method_scope(self):
        doc = copy.deepcopy(self.doc)
        entry = doc.pop(self.key)
        printed, pdf = SCOPES[QUALIFIER_KEY]
        entry.update(printed=printed, pdf=pdf)
        doc[QUALIFIER_KEY] = entry
        r, raw = self.receipt(doc)
        with self.assertRaisesRegex(ValueError, 'scope_shape'): self.check(r, raw)
        r['method'] = 'unrecognized'
        with self.assertRaisesRegex(ValueError, 'scope_shape'): self.check(r, raw)
        r['method'] = QUALIFIER_METHOD
        self.assertEqual(self.check(r, raw)[-1], 'cd-framework-index-receipt/v1')
        r, raw = self.receipt()
        r['method'] = QUALIFIER_METHOD
        with self.assertRaisesRegex(ValueError, 'scope_shape'): self.check(r, raw)

    def test_receipt_shape_and_exact_flag(self):
        for change in ({'unexpected': 1}, {'actual_readback_exact': 1}, {'index_readback_bytes': True}, {'semantic_readback_bytes': 0}):
            r, raw = self.receipt()
            r.update(change)
            with self.assertRaises(ValueError): self.check(r, raw)

    def test_wrong_snapshot_and_semantic_bytes(self):
        r, raw = self.receipt()
        with self.assertRaisesRegex(ValueError, 'snapshot_mismatch'): self.check(r, raw+b' ')
        with self.assertRaisesRegex(ValueError, 'semantic_bytes_mismatch'): self.check(r, raw, semantic=b'wrong')

    def test_wrong_confirmation(self):
        r, raw = self.receipt()
        for change in ({'status': 'preflighted'}, {'source': 'wrong'}, {'path': 'wrong'}, {'commit_sha': 'd'*40}, {'candidate_sha256': 'd'*64}):
            with self.assertRaises(ValueError): self.check(r, raw, confirm={**self.confirm, **change})

    def test_wrong_manifest_or_source(self):
        r, raw = self.receipt()
        with self.assertRaisesRegex(ValueError, 'manifest_mismatch'): self.check(r, raw, path='sources/manifests/Other.yml')
        for change in ({'edition': 'SR2'}, {'physical_pdf_pages': 150}, {'source_pdf_sha256': 'd'*64}):
            r, raw = self.receipt({**self.doc, **change})
            with self.assertRaisesRegex(ValueError, 'manifest_source_identity'): self.check(r, raw)

    def test_duplicate_or_unrecognized_registration(self):
        for doc in ({**self.doc, 'duplicate': self.doc[self.key]}, {k:v for k,v in self.doc.items() if k != self.key}):
            r, raw = self.receipt(doc)
            with self.assertRaisesRegex(ValueError, 'registration_missing_or_duplicate'): self.check(r, raw)

    def test_conflicting_registration_alias(self):
        doc = copy.deepcopy(self.doc)
        doc[self.key]['record_id'] = 'wrong'
        r, raw = self.receipt(doc)
        with self.assertRaisesRegex(ValueError, 'registration_shape'): self.check(r, raw)

    def test_wrong_registration_fields(self):
        for change in ({'printed': [9, 15]}, {'pdf': [11, 17]}, {'new_global_contiguous_pages': True}, {'confirmation': 'unverified'}, {'semantic_blob': 'd'*40}, {'immutable_sha256': 'd'*64}, {'path': 'wrong'}):
            doc = copy.deepcopy(self.doc)
            doc[self.key].update(change)
            r, raw = self.receipt(doc)
            with self.assertRaisesRegex(ValueError, 'registration_scope_or_identity'): self.check(r, raw)


if __name__ == '__main__':
    unittest.main()
