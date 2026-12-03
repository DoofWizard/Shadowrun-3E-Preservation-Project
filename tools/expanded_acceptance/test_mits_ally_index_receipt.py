"""Isolated receipt-envelope fixtures; no production writes or acceptance."""
import copy
import unittest

from mits_ally_index_receipt import MANIFEST, SCOPES, applies, envelope
from validator import blob, sha


class AllyIndexReceiptTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = b'fixture manifest\n'
        self.semantic = b'fixture record\n'
        self.path = next(iter(SCOPES))
        s = list(SCOPES[self.path])
        s[2], s[4] = blob(self.semantic), blob(self.snapshot)
        self.scope = tuple(s)
        rid, sem, sb, idx, ib, parent, prior, n, printed, pdf, rp, rf, ap, af, pre = self.scope
        self.receipt = dict(kind='live_verified_transaction', date='2026-12-03', record_id=rid,
                            semantic_commit=sem, semantic_blob=sb, index_commit=idx,
                            index_manifest_blob=ib, prior_manifest_blob=parent,
                            index_candidate_sha256=sha(self.snapshot), registration_index_zero_based=n,
                            prewrite_archive_sha256=pre, formal_acceptance=False, global_page_credit=0,
                            connector_readback_observed_at='fixture', transport={}, mechanical_delta={},
                            limitations=[], readback_checks={
                                k: dict(connector_sha=p, independently_computed_git_blob=p,
                                        bytes=len(raw), byte_identical=True)
                                for k,p,raw in [('semantic_commit_and_main',sb,self.semantic),
                                                ('index_commit_and_main',ib,self.snapshot)]})

    def test_fixture_envelope(self):
        envelope(self.receipt, self.snapshot, self.semantic, self.scope)

    def test_narrow_dispatch(self):
        self.assertTrue(applies(MANIFEST,self.receipt,{'path':self.path}))
        self.assertFalse(applies(MANIFEST,self.receipt,{'path':'other.yml'}))
        self.assertFalse(applies('other.yml',self.receipt,{'path':self.path}))
        self.assertFalse(applies(MANIFEST,{'kind':'other'}, {'path':self.path}))
        self.assertFalse(applies(MANIFEST,self.receipt,None))

    def test_reject_altered_identity(self):
        for k,v in [('semantic_blob','f'*40), ('index_commit','f'*40), ('global_page_credit',False),
                    ('formal_acceptance',0), ('registration_index_zero_based',str(self.scope[7])),
                    ('prewrite_archive_sha256','f'*64), ('record_id','other')]:
            with self.subTest(key=k):
                r=copy.deepcopy(self.receipt); r[k]=v
                with self.assertRaisesRegex(ValueError,'mits_ally_receipt_identity'):
                    envelope(r,self.snapshot,self.semantic,self.scope)

    def test_reject_omissions_and_corrupt_bytes(self):
        r=copy.deepcopy(self.receipt); del r['limitations']
        with self.assertRaisesRegex(ValueError,'mits_ally_receipt_fields'):
            envelope(r,self.snapshot,self.semantic,self.scope)
        with self.assertRaisesRegex(ValueError,'mits_ally_original_blob'):
            envelope(self.receipt,self.snapshot,b'changed',self.scope)
        with self.assertRaisesRegex(ValueError,'mits_ally_receipt_identity'):
            envelope(self.receipt,b'changed',self.semantic,self.scope)

    def test_reject_false_readback(self):
        for key in self.receipt['readback_checks']:
            with self.subTest(key=key):
                r=copy.deepcopy(self.receipt); r['readback_checks'][key]['byte_identical']=False
                with self.assertRaisesRegex(ValueError,'mits_ally_readback_checks'):
                    envelope(r,self.snapshot,self.semantic,self.scope)


if __name__ == '__main__':
    unittest.main()
