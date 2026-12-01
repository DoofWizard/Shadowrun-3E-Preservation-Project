"""Synthetic exact-shape regression tests; not original receipt proof."""
import copy
import json
import unittest

from inline_index_receipt import blob, verify_bytes
from sota63_example_index_receipts import MANIFEST, SOURCE, PDF_SHA, RECORDS


class ExampleReceiptTests(unittest.TestCase):
    def fixture(self, path):
        rid, p, q, pr, qr, key, cp, cq = RECORDS[path]
        confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE,
                       pdf_sha256=PDF_SHA, path=path, record_id=rid, printed_pages=p, pdf_pages=q,
                       commit_sha='a'*40, expected_blob_sha='b'*40, readback_blob_sha='b'*40,
                       candidate_sha256='c'*64, immutable_sha256='d'*64)
        entry = dict(id=rid, path=path, range_printed=pr, range_pdf=qr, content_class='character_option',
                     commit='a'*40, blob='b'*40, gate='verified', contiguous_advance=False)
        correction = dict(record=rid, path=path, printed=cp, pdf=cq, original_pdf_sha256=PDF_SHA,
                          semantic_commit='a'*40, semantic_blob='b'*40, candidate_sha256='c'*64,
                          immutable_sha256='d'*64, confirmation='verified', new_global_contiguous_pages=0,
                          previous_manifest_blob='f'*40)
        doc = dict(id=SOURCE, catalog_number='FanPro10664', publisher='FanPro', edition='SR3',
                   source_pdf_sha256=PDF_SHA, postscan_verified_mechanics_recovery=dict(
                   source_pdf_sha256=PDF_SHA, verified_semantic_records=[entry]))
        doc[key] = correction
        receipt = dict(manifest='live/'+MANIFEST, index_commit='e'*40, manifest_blob='',
                       commit_readback_exact=True, live_readback_exact=True,
                       semantic_commit='a'*40, semantic_blob='b'*40)
        return receipt, doc, confirm, key

    def check(self, r, m, c, parent='f'*40):
        raw = json.dumps(m).encode()
        r = dict(r, manifest_blob=blob(raw))
        return verify_bytes(json.dumps(r).encode(), raw, MANIFEST, 'e'*40, blob(raw), parent, confirm=c)

    def test_all_three_scopes(self):
        for path in RECORDS:
            r, m, c, key = self.fixture(path)
            out = self.check(r, m, c)
            self.assertEqual(out['schema'], 'sota63-example-index-readback/v1')
            self.assertFalse(out['formal_acceptance'])
            self.assertFalse(out['receipt_prior_blob_checked'])
            del m[key]['previous_manifest_blob']
            self.check(r, m, c)

    def test_receipt_fields_and_exact_flags(self):
        r, m, c, _ = self.fixture(next(iter(RECORDS)))
        for delta in ({'commit_readback_exact': 1}, {'live_readback_exact': False},
                      {'manifest': MANIFEST}, {'semantic_blob': '0'*40},
                      {'index_commit': '0'*40}, {'invented_parent': 'f'*40}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.check(dict(r, **delta), m, c)
        for k in set(r)-{'manifest_blob'}:
            bad = dict(r); del bad[k]
            with self.subTest(missing=k), self.assertRaises(ValueError):
                self.check(bad, m, c)

    def test_confirm_and_scope(self):
        r, m, c, _ = self.fixture(next(iter(RECORDS)))
        for delta in ({'source': 'other'}, {'status': 'preflighted'}, {'pdf_sha256': '0'*64},
                      {'path': 'other.yml'}, {'printed_pages': '53'}, {'pdf_pages': '52'},
                      {'record_id': 'other'}, {'expected_blob_sha': '0'*40},
                      {'candidate_sha256': '0'*64}, {'immutable_sha256': '0'*64}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.check(r, m, dict(c, **delta))

    def test_index_and_correction_integrity(self):
        r, m, c, key = self.fixture(next(iter(RECORDS)))
        for delta in ({'gate': 'pending'}, {'range_pdf': [54, 54]}, {'content_class': 'rule_exact'},
                      {'contiguous_advance': 0}, {'commit_sha': '0'*40}, {'blob': '0'*40}):
            bad = copy.deepcopy(m); bad['postscan_verified_mechanics_recovery']['verified_semantic_records'][0].update(delta)
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.check(r, bad, c)
        bad = copy.deepcopy(m); rows = bad['postscan_verified_mechanics_recovery']['verified_semantic_records']; rows.append(rows[0])
        with self.assertRaises(ValueError): self.check(r, bad, c)
        for delta in ({'printed': [51, 52]}, {'new_global_contiguous_pages': False},
                      {'semantic_blob': '0'*40}, {'previous_manifest_blob': '0'*40}):
            bad = copy.deepcopy(m); bad[key].update(delta)
            with self.subTest(delta=delta), self.assertRaises(ValueError): self.check(r, bad, c)
        for delta in ({'edition': 'SR2'}, {'source_pdf_sha256': '0'*64}):
            with self.assertRaises(ValueError): self.check(r, dict(m, **delta), c)
        with self.assertRaises(ValueError): self.check(r, m, c, parent=None)
