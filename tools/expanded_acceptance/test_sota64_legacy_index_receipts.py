"""Synthetic routing/validation regressions; real archived bytes tested separately."""
import json
import unittest
from unittest.mock import patch
from inline_index_receipt import blob, digest, verify as inline_verify
from sota64_legacy_index_receipts import PINS, applies, verify
from sota64_correction_receipts import MOTION, SNITCH, SCOPES
from sota64_index_receipts import SOURCE, PDF_SHA, MANIFEST, folios
from test_sota64_correction_receipts import art, enc, History


def ptr(doc, pointer):
    for part in pointer.strip('/').split('/'):
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]
    return doc


class LegacyReceiptTests(unittest.TestCase):
    def fixture(self, path):
        sc, index, immutable = 'a'*40, 'b'*40, 'c'*64
        raw, receipt = b'synthetic old rule', b'synthetic original receipt'
        rid, printed, pdf, cls, *_ = SCOPES[path]
        sb = blob(raw)
        confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                       path=path, record_id=rid, printed_pages=folios(printed), pdf_pages=folios(pdf),
                       commit_sha=sc, readback_blob_sha=sb, expected_blob_sha=sb,
                       candidate_sha256=digest(raw), immutable_sha256=immutable)
        entry = dict(id=rid, path=path, range_printed=printed, range_pdf=pdf, content_class=cls,
                     commit=sc, blob=sb, gate='verified', contiguous_advance=False)
        doc = dict(id=SOURCE, catalog_number='FanPro25004', publisher='FanPro', edition='SR3',
                   source_pdf_sha256=PDF_SHA, physical_pdf_pages=170, verified_semantic_records=[entry])
        snap = enc(doc); ib = blob(snap)
        tx = dict(confirm=confirm, index_commit=index, historical_index_receipt_artifact=art(receipt),
                  historical_index_snapshot_artifact=art(snap))
        t = dict(status='new_or_changed_verified_registration', index_commit=index,
                 index_pointer='/verified_semantic_records/0', prior_same_record_registrations=1,
                 formal_acceptance=False, index_parent='d'*40)
        g = History({(path, sc):raw, (path, None):raw, (MANIFEST, index):snap})
        pins = {sc:(path,sb,index,ib,digest(receipt),immutable)}
        return g,receipt,snap,tx,t,pins

    def check(self, f):
        g,r,s,tx,t,pins=f
        with patch.dict(PINS,pins,clear=True), patch('index_transition.verify',return_value=dict(t)):
            return verify(g,r,s,tx,t,json.loads,ptr)

    def test_custody_and_formal_acceptance_remain_false(self):
        for p in (MOTION,SNITCH):
            result=self.check(self.fixture(p))
            self.assertFalse(result['formal_acceptance'])
            self.assertFalse(result['independent_custody_attested_by_adapter'])
            self.assertFalse(result['predecessor_original_receipt_verified'])

    def test_superseded_live_record_rejected(self):
        f=self.fixture(MOTION); f[0].files[(MOTION,None)]=b'new rule'
        with self.assertRaisesRegex(ValueError,'historical_record_view'): self.check(f)

    def test_altered_original_receipt_rejected(self):
        f=list(self.fixture(SNITCH)); f[1]+=b' '
        with self.assertRaisesRegex(ValueError,'original_receipt_digest'): self.check(f)

    def test_wrong_confirm_identity_rejected(self):
        for k,v in [('path',SNITCH),('pdf_pages','99'),('immutable_sha256','e'*64),('status','preflighted')]:
            f=self.fixture(MOTION); f[3]['confirm'][k]=v
            with self.assertRaisesRegex(ValueError,'confirm_identity'): self.check(f)

    def test_forged_transition_rejected(self):
        g,r,s,tx,t,pins=self.fixture(MOTION)
        with patch.dict(PINS,pins,clear=True),patch('index_transition.verify',return_value=dict(t,index_parent='e'*40)):
            with self.assertRaisesRegex(ValueError,'actual_transition'): verify(g,r,s,tx,t,json.loads,ptr)

    def test_unknown_commit_never_selects_legacy(self):
        self.assertFalse(applies({'path':MOTION,'commit_sha':'f'*40}))
        self.assertFalse(applies({'path':SNITCH,'commit_sha':[]}))
        self.assertFalse(applies(None))

    def test_production_dispatch_does_not_fall_through(self):
        g,r,s,tx,t,pins=self.fixture(MOTION)
        # The dispatch parses JSON before selecting the adapter.
        r=enc({'synthetic':'receipt'}); tx['historical_index_receipt_artifact']=art(r)
        with patch.dict(PINS,pins,clear=True),patch('sota64_legacy_index_receipts.verify',side_effect=ValueError('legacy_failure')) as legacy,patch('sota64_correction_receipts.verify') as correction:
            with self.assertRaisesRegex(ValueError,'legacy_failure'): inline_verify(g,MANIFEST,tx,t)
            legacy.assert_called_once();correction.assert_not_called()


if __name__ == '__main__':
    unittest.main()
