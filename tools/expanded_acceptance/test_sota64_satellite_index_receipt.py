"""Synthetic tests of the exact observed p30-32 compact index receipt shape."""
import copy
import hashlib
import json
import unittest

from inline_index_receipt import blob, verify_bytes
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, SATELLITE, SATELLITE_RECORDS, adapt


class SatelliteReceiptTests(unittest.TestCase):
    def setUp(self):
        rid, pp, pdf = SATELLITE_RECORDS[SATELLITE]
        self.confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                            path=SATELLITE, record_id=rid, printed_pages='30-32', pdf_pages='31-33',
                            commit_sha='a'*40, readback_blob_sha='b'*40, expected_blob_sha='b'*40,
                            candidate_sha256='c'*64, immutable_sha256='d'*64)
        self.doc = dict(id=SOURCE, catalog_number='FanPro25004', publisher='FanPro', edition='SR3',
                        source_pdf_sha256=PDF_SHA, physical_pdf_pages=170,
                        verified_semantic_records=[dict(id=rid,path=SATELLITE,range_printed=pp,range_pdf=pdf,
                        content_class='rule_exact',commit='a'*40,blob='b'*40,gate='verified',contiguous_advance=False)])

    def pack(self, doc=None):
        raw = json.dumps(self.doc if doc is None else doc).encode()
        r = dict(status='verified',index_commit_sha='e'*40,index_blob_sha=blob(raw),
                 index_sha256=hashlib.sha256(raw).hexdigest(),semantic_commit_sha='a'*40,
                 semantic_blob_sha='b'*40,record_id=self.confirm['record_id'],source=SOURCE,
                 exact_bytes_match=True,global_contiguous_pages=0)
        return r,raw

    def test_inline_scope(self):
        r,raw = self.pack()
        result = verify_bytes(json.dumps(r).encode(),raw,MANIFEST,'e'*40,blob(raw),confirm=self.confirm)
        self.assertEqual(result['schema'],'sota64-satellite-scope-index-receipt/v1')
        self.assertFalse(result['formal_acceptance'])

    def test_receipt_variants(self):
        r,raw = self.pack()
        for delta in ({'exact_bytes_match':1},{'global_contiguous_pages':False},{'global_contiguous_pages':1},
                      {'index_sha256':'0'*64},{'semantic_commit_sha':'0'*40},{'semantic_blob_sha':'0'*40},
                      {'source':'other'},{'record_id':'other'},{'extra':True}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                adapt(dict(r,**delta),raw,MANIFEST,self.confirm,parse=json.loads)

    def test_scope_and_record(self):
        r,raw = self.pack()
        for delta in ({'path':'rules/other.yml'},{'printed_pages':'30-31'},{'pdf_pages':'30-32'},
                      {'source':'other'},{'record_id':'other'},{'expected_blob_sha':'0'*40}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                adapt(r,raw,MANIFEST,dict(self.confirm,**delta),parse=json.loads)

    def test_malformed_registration(self):
        for delta in ({'range_pdf':[30,32]},{'range_printed':[30,31]},{'content_class':'equipment_stat'},
                      {'gate':'pending'},{'contiguous_advance':0},{'commit':'0'*40}):
            doc=copy.deepcopy(self.doc); doc['verified_semantic_records'][0].update(delta)
            r,raw=self.pack(doc)
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                adapt(r,raw,MANIFEST,self.confirm,parse=json.loads)
        doc=copy.deepcopy(self.doc);doc['verified_semantic_records'].append(doc['verified_semantic_records'][0]);r,raw=self.pack(doc)
        with self.assertRaises(ValueError): adapt(r,raw,MANIFEST,self.confirm,parse=json.loads)

    def test_wrong_publication(self):
        for delta in ({'edition':'SR2'},{'catalog_number':'FanPro10664'},{'physical_pdf_pages':169}):
            r,raw=self.pack(dict(self.doc,**delta))
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                adapt(r,raw,MANIFEST,self.confirm,parse=json.loads)


if __name__ == '__main__': unittest.main()
