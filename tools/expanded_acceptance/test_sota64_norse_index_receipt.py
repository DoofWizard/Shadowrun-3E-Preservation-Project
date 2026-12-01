"""Synthetic regressions for the narrowly scoped Norse correction receipt."""
import copy
import hashlib
import json
import unittest

from inline_index_receipt import blob, verify_bytes
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, NORSE, NORSE_RECORDS


class NorseReceiptTests(unittest.TestCase):
    def setUp(self):
        rid, p, q = NORSE_RECORDS[NORSE]
        self.confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE,
                            pdf_sha256=PDF_SHA, path=NORSE, record_id=rid,
                            printed_pages='126-127', pdf_pages='127-128',
                            commit_sha='a'*40, readback_blob_sha='b'*40,
                            expected_blob_sha='b'*40, candidate_sha256='c'*64,
                            immutable_sha256='d'*64)
        self.doc = dict(id=SOURCE, catalog_number='FanPro25004', publisher='FanPro',
                        edition='SR3', source_pdf_sha256=PDF_SHA, physical_pdf_pages=170,
                        verified_semantic_records=[dict(id=rid, path=NORSE, range_printed=p[:],
                            range_pdf=q[:], content_class='rule_exact', commit='a'*40,
                            blob='b'*40, gate='verified', contiguous_advance=False)])

    def pack(self, doc):
        raw = json.dumps(doc).encode()
        return dict(commit_sha='e'*40, blob_sha=blob(raw),
                    manifest_sha256=hashlib.sha256(raw).hexdigest(),
                    semantic_commit='a'*40, semantic_blob='b'*40,
                    committed_readback_exact=True, live_readback_exact=True,
                    contiguous_advance=False), raw

    def check(self, r, raw, c=None):
        return verify_bytes(json.dumps(r).encode(), raw, MANIFEST, 'e'*40, blob(raw),
                            confirm=self.confirm if c is None else c)

    def test_narrow_success(self):
        r, raw = self.pack(self.doc)
        out = self.check(r, raw)
        self.assertEqual(out['schema'], 'sota64-norse-index-receipt/v1')
        self.assertFalse(out['formal_acceptance'])
        self.assertFalse(out['receipt_prior_blob_checked'])

    def test_receipt_integrity_and_strict_flags(self):
        r, raw = self.pack(self.doc)
        for changes in ({'committed_readback_exact': 1}, {'live_readback_exact': False},
                        {'contiguous_advance': 0}, {'contiguous_advance': True},
                        {'manifest_sha256': '0'*64}, {'semantic_commit': '0'*40},
                        {'semantic_blob': '0'*40}, {'invented_parent': '0'*40},
                        {'commit_sha': '0'*40}, {'blob_sha': '0'*40}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(dict(r, **changes), raw)
        for key in r:
            bad = dict(r); del bad[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.check(bad, raw)

    def test_source_and_scope(self):
        r, raw = self.pack(self.doc)
        for changes in ({'source': 'other'}, {'pdf_sha256': '0'*64},
                        {'path': 'rules/other.yml'}, {'record_id': 'other'},
                        {'pdf_pages': '126-127'}, {'printed_pages': '127-128'},
                        {'expected_blob_sha': '0'*40}, {'status': 'preflighted'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(r, raw, dict(self.confirm, **changes))

    def test_registration_and_source_snapshot(self):
        for changes in ({'gate': 'pending'}, {'range_pdf': [126, 127]},
                        {'content_class': 'campaign_guidance'}, {'contiguous_advance': 0},
                        {'commit': '0'*40}, {'commit_sha': 'a'*40}):
            doc = copy.deepcopy(self.doc); doc['verified_semantic_records'][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(*self.pack(doc))
        doc = copy.deepcopy(self.doc)
        doc['verified_semantic_records'].append(doc['verified_semantic_records'][0])
        with self.assertRaises(ValueError):
            self.check(*self.pack(doc))
        for changes in ({'edition': 'SR2'}, {'physical_pdf_pages': 169}):
            with self.assertRaises(ValueError):
                self.check(*self.pack(dict(self.doc, **changes)))

    def test_weak_readback_not_admitted(self):
        r, raw = self.pack(self.doc)
        weak = dict(commit=r['commit_sha'], blob=r['blob_sha'], bytes=len(raw),
                    sha256=r['manifest_sha256'], semantic_commit=r['semantic_commit'],
                    semantic_blob=r['semantic_blob'], readback='local digest match only')
        with self.assertRaisesRegex(ValueError, 'unsupported_receipt_schema'):
            self.check(weak, raw)
