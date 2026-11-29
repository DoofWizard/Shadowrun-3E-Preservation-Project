"""Synthetic schema regressions; real archive diagnostics run separately."""
import copy
import hashlib
import json
import unittest
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, RECORDS, adapt, folios


class Sota64IndexTests(unittest.TestCase):
    def fixture(self, path):
        rid, p, q = RECORDS[path]
        confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                       path=path, record_id=rid, printed_pages=folios(p), pdf_pages=folios(q),
                       commit_sha='a'*40, readback_blob_sha='b'*40, expected_blob_sha='b'*40,
                       candidate_sha256='c'*64, immutable_sha256='d'*64)
        doc = dict(id=SOURCE, catalog_number='FanPro25004', publisher='FanPro', edition='SR3',
                   source_pdf_sha256=PDF_SHA, physical_pdf_pages=170,
                   verified_semantic_records=[dict(id=rid, path=path, range_printed=p[:], range_pdf=q[:],
                   content_class='rule_exact', commit='a'*40, blob='b'*40, gate='verified', contiguous_advance=False)])
        return confirm, doc

    def pack(self, doc):
        raw = json.dumps(doc).encode()
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        return dict(path=MANIFEST, commit_sha='e'*40, content_sha=blob, blob_sha=blob,
                    live_and_committed_readbacks_equal=True), raw

    def test_both_exact_schemas(self):
        for path in RECORDS:
            confirm, doc = self.fixture(path)
            r, raw = self.pack(doc)
            self.assertEqual(adapt(r, raw, MANIFEST, confirm, parse=json.loads),
                             ('e'*40, r['blob_sha'], MANIFEST, None, 'sota64-old-world-magic-index-receipt/v1'))

    def test_receipt_aliases_flags_and_bytes(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        r, raw = self.pack(doc)
        for bad in (dict(r, content_sha='0'*40), dict(r, live_and_committed_readbacks_equal=1),
                    dict(r, invented_parent='0'*40), dict(r, path='sources/manifests/Other.yml')):
            with self.assertRaises(ValueError):
                adapt(bad, raw, MANIFEST, c, parse=json.loads)
        with self.assertRaises(ValueError):
            adapt(r, raw+b' ', MANIFEST, c, parse=json.loads)

    def test_wrong_source_or_confirm(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        r, raw = self.pack(doc)
        for bad in (dict(c, source='other'), dict(c, status='preflighted'), dict(c, pdf_pages='999'),
                    dict(c, readback_blob_sha='0'*40), dict(c, candidate_sha256='x'), dict(c, path='rules/other.yml')):
            with self.assertRaises(ValueError):
                adapt(r, raw, MANIFEST, bad, parse=json.loads)

    def test_reject_wrong_scope_duplicate_and_gate(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        for changes in ({'gate':'pending'}, {'range_pdf':[123,126]}, {'content_class':'campaign_guidance'},
                        {'contiguous_advance':0}, {'commit':'f'*40}, {'commit_sha':'a'*40}):
            bad = copy.deepcopy(doc); bad['verified_semantic_records'][0].update(changes)
            r, raw = self.pack(bad)
            with self.assertRaises(ValueError):
                adapt(r, raw, MANIFEST, c, parse=json.loads)
        bad = copy.deepcopy(doc); bad['verified_semantic_records'].append(bad['verified_semantic_records'][0])
        r, raw = self.pack(bad)
        with self.assertRaises(ValueError):
            adapt(r, raw, MANIFEST, c, parse=json.loads)


if __name__ == '__main__':
    unittest.main()
