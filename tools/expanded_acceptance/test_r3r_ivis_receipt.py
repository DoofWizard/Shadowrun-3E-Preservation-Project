"""Independent synthetic fixture for the observed IVIS seven-key receipt shape.
No original archived data or historical attestations are manufactured here.
"""
import copy
import json
import unittest
import yaml
from inline_index_receipt import blob, verify_bytes

PATH = 'rules/drones/r3-revised-ivis-eligibility-allocation-p43.yml'
RID = 'rule.drones.r3-revised-ivis-eligibility-allocation-p43'
MANIFEST = 'sources/manifests/Rigger3Revised.yml'
SOURCE = 'source.fanpro-10662'
SHA = '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'


class IVISReceiptTests(unittest.TestCase):
    def check(self, mutate=None, tamper=False):
        confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE,
                       pdf_sha256=SHA, path=PATH, record_id=RID, commit_sha='a'*40,
                       expected_blob_sha='b'*40, readback_blob_sha='b'*40,
                       candidate_sha256='c'*64, immutable_sha256='d'*64,
                       printed_pages='43', pdf_pages='45')
        entry = dict(id=RID, path=PATH, commit='a'*40, blob='b'*40, gate='verified',
                     baseline_sha256='f'*64, candidate_sha256='c'*64, immutable_sha256='d'*64,
                     range_printed=[43,43], range_pdf=[45,45], content_class='rule_exact',
                     original_source_sha256=SHA, contiguous_advance=False)
        doc = dict(id=SOURCE, source_pdf_sha256=SHA, catalog_number='FanPro10662',
                   edition='Shadowrun Third Edition', publisher='FanPro',
                   verified_semantic_records=[entry])
        receipt = dict(semantic_commit='a'*40, semantic_blob='b'*40, manifest_commit='e'*40,
                       commit_readback_exact=True, live_readback_exact=True, registration_count=1)
        if mutate:
            mutate(doc, entry, receipt, confirm)
        snap = yaml.safe_dump(doc).encode()
        receipt['manifest_blob'] = blob(snap)
        return verify_bytes(json.dumps(receipt).encode(), snap + (b'\n' if tamper else b''),
                            MANIFEST, 'e'*40, blob(snap), confirm=confirm)

    def test_exact_shape(self):
        result = self.check()
        self.assertEqual(result['schema'], 'r3r-qualified-index-receipt/v1')
        self.assertEqual(result['status'], 'consistent_original_index_artifacts')
        self.assertFalse(result['formal_acceptance'])
        self.assertFalse(result['receipt_prior_blob_checked'])

    def test_no_other_record_authorization(self):
        def other(d,e,r,c):
            e.update(path='rules/drones/unrelated.yml', id='rule.drones.unrelated')
            c.update(path=e['path'], record_id=e['id'])
        with self.assertRaisesRegex(ValueError, 'r3r_mm_record_path_required'):
            self.check(other)

    def test_confirm_identity(self):
        for k,v in [('source','other'),('pdf_sha256','0'*64),('record_id','other'),
                    ('status','pending'),('printed_pages','44'),('pdf_pages','43'),
                    ('commit_sha','0'*40),('expected_blob_sha','0'*40),
                    ('candidate_sha256','0'*64),('immutable_sha256','0'*64)]:
            with self.subTest(key=k), self.assertRaises(ValueError):
                self.check(lambda d,e,r,c:c.update({k:v}))

    def test_receipt_integrity(self):
        for k,v in [('semantic_commit','0'*40),('semantic_blob','0'*40),
                    ('commit_readback_exact',1),('live_readback_exact',False),
                    ('registration_count',True),('registration_count',2),('extra',True)]:
            with self.subTest(key=k), self.assertRaises(ValueError):
                self.check(lambda d,e,r,c:r.update({k:v}))
        with self.assertRaises(ValueError):
            self.check(lambda d,e,r,c:r.pop('registration_count'))

    def test_registration_integrity(self):
        for k,v in [('range_printed',[43.0,43.0]),('range_pdf',[43,43]),
                    ('content_class','equipment_stat'),('contiguous_advance',True),
                    ('original_source_sha256','0'*64),('candidate_sha256','0'*64),
                    ('baseline_sha256','x'),('immutable_sha256','0'*64),('gate','pending')]:
            with self.subTest(key=k), self.assertRaises(ValueError):
                self.check(lambda d,e,r,c:e.update({k:v}))
        def duplicate(d,e,r,c):
            d['verified_semantic_records'].append(copy.deepcopy(e))
            r['registration_count']=2
        with self.assertRaises(ValueError):
            self.check(duplicate)

    def test_snapshot_integrity(self):
        for k,v in [('edition','SR2'),('publisher','other'),('catalog_number','other'),
                    ('source_pdf_sha256','0'*64)]:
            with self.subTest(key=k), self.assertRaises(ValueError):
                self.check(lambda d,e,r,c:d.update({k:v}))
        with self.assertRaisesRegex(ValueError,'snapshot_blob_mismatch'):
            self.check(tamper=True)


if __name__ == '__main__':
    unittest.main()
