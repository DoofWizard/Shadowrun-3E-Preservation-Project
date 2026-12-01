"""Synthetic regressions for one original field-gear receipt format."""
import copy
import json
import unittest

from inline_index_receipt import blob, verify_bytes
from sota63_field_gear_index_receipt import MANIFEST, SOURCE, PDF_SHA, PATH, ID, CORRECTION, PRIOR_COMMIT, PRIOR_BLOB


class FieldGearReceiptTests(unittest.TestCase):
    def setUp(self):
        self.c = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                      path=PATH, record_id=ID, printed_pages='73-75', pdf_pages='74-76',
                      commit_sha='a'*40, readback_blob_sha='b'*40, expected_blob_sha='b'*40,
                      candidate_sha256='c'*64, immutable_sha256='d'*64)
        entry = dict(id=ID, path=PATH, range_printed=[73,75], range_pdf=[74,76], content_class='equipment_stat',
                     commit='a'*40, blob='b'*40, gate='verified', contiguous_advance=False)
        correction = dict(record=ID, source=SOURCE, source_pdf_sha256=PDF_SHA,
                          actual_source_verification='source_pdf_hash_verified', printed_pages=[73,74,75],
                          physical_pdf_pages=[74,75,76], prior_commit=PRIOR_COMMIT, prior_blob=PRIOR_BLOB,
                          semantic_commit='a'*40, semantic_blob='b'*40, candidate_sha256='c'*64,
                          immutable_sha256='d'*64, confirmation='verified', new_global_contiguous_pages=0)
        self.m = dict(id=SOURCE, catalog_number='FanPro10664', publisher='FanPro', edition='SR3',
                      source_pdf_sha256=PDF_SHA, postscan_verified_mechanics_recovery=dict(
                      source_pdf_sha256=PDF_SHA, verified_semantic_records=[entry]))
        self.m[CORRECTION] = correction
        self.r = dict(commit_sha='e'*40, manifest_blob_sha='', semantic_commit_sha='a'*40,
                      semantic_blob_sha='b'*40, exact_commit_and_live_content_match=True, status='indexed')

    def check(self, r, m, c):
        raw = json.dumps(m).encode()
        return verify_bytes(json.dumps(dict(r, manifest_blob_sha=blob(raw))).encode(), raw,
                            MANIFEST, 'e'*40, blob(raw), 'f'*40, confirm=c)

    def test_narrow_success(self):
        result = self.check(self.r, self.m, self.c)
        self.assertEqual(result['schema'], 'sota63-field-gear-index-receipt/v1')
        self.assertFalse(result['formal_acceptance'])
        self.assertFalse(result['receipt_prior_blob_checked'])

    def test_receipt_and_confirm_rejections(self):
        for delta in ({'status':'verified'}, {'exact_commit_and_live_content_match':1},
                      {'semantic_blob_sha':'0'*40}, {'commit_sha':'0'*40}, {'extra':True}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.check(dict(self.r, **delta), self.m, self.c)
        for delta in ({'source':'other'}, {'pdf_pages':'73-75'}, {'record_id':'other'},
                      {'status':'preflighted'}, {'candidate_sha256':'0'*64}, {'expected_blob_sha':'0'*40}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.check(self.r, self.m, dict(self.c, **delta))

    def test_scope_predecessor_and_registration_rejections(self):
        for delta in ({'prior_blob':'0'*40}, {'prior_commit':'0'*40}, {'new_global_contiguous_pages':False},
                      {'physical_pdf_pages':[73,74,75]}, {'immutable_sha256':'0'*64}):
            bad = copy.deepcopy(self.m); bad[CORRECTION].update(delta)
            with self.subTest(delta=delta), self.assertRaises(ValueError): self.check(self.r, bad, self.c)
        for delta in ({'range_pdf':[73,75]}, {'gate':'pending'}, {'content_class':'rule_exact'},
                      {'contiguous_advance':0}, {'blob_sha':'0'*40}):
            bad = copy.deepcopy(self.m); bad['postscan_verified_mechanics_recovery']['verified_semantic_records'][0].update(delta)
            with self.subTest(delta=delta), self.assertRaises(ValueError): self.check(self.r, bad, self.c)
        bad = copy.deepcopy(self.m); rows = bad['postscan_verified_mechanics_recovery']['verified_semantic_records']; rows.append(rows[0])
        with self.assertRaises(ValueError): self.check(self.r, bad, self.c)
