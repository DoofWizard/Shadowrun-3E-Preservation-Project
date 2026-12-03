"""Synthetic guard tests; authentic original receipts stay in private custody."""
import json
import unittest
from unittest.mock import patch
import sota64_dossier_receipt as d


class ExactDossierGuardTests(unittest.TestCase):
    def confirm(self):
        return {'path':d.PATH,'commit_sha':d.SC,'protocol':'sr3-gate/v1','status':'verified',
                'source':d.SOURCE,'pdf_sha256':d.PDF_SHA,'record_id':d.RID,'printed_pages':'32-33',
                'pdf_pages':'33-34','expected_blob_sha':d.SB,'readback_blob_sha':d.SB}

    def receipt(self):
        return {'semantic_commit':d.SC,'semantic_blob':d.SB,'semantic_exact_bytes':True,
                'index_commit':d.IC,'index_blob':d.IB,'index_exact_bytes':True,
                'independent_connector_git_blob_calculation':True,'new_global_contiguous_pages':0}

    def test_scope_is_exact_replacement(self):
        self.assertTrue(d.applies(self.confirm()))
        for k,v in [('path','other'),('commit_sha','0'*40)]:
            c=self.confirm();c[k]=v;self.assertFalse(d.applies(c))
        self.assertFalse(d.applies(None))

    def test_confirm_scope_rejects_wrong_source_or_folios(self):
        for k,v in [('source','wrong'),('pdf_pages','32-33'),('printed_pages','33-34'),('pdf_sha256','0'*64)]:
            c=self.confirm();c[k]=v
            with self.assertRaisesRegex(ValueError,'confirm_scope'):
                d.verify(None,{},b'',b'',{'confirm':c},{},json.loads,None)

    def test_substituted_receipt_rejected_before_git(self):
        r=self.receipt();raw=json.dumps(r).encode()
        with self.assertRaisesRegex(ValueError,'original_receipt'):
            d.verify(None,r,raw,b'',{'confirm':self.confirm()},{},json.loads,None)

    def test_exact_shape_remains_required_even_at_digest(self):
        for k,v in [('semantic_exact_bytes',1),('index_exact_bytes',False),('new_global_contiguous_pages',False),('index_blob','0'*40)]:
            r=self.receipt();r[k]=v;raw=json.dumps(r).encode()
            with patch.object(d,'READBACK',d.digest(raw)):
                with self.assertRaisesRegex(ValueError,'original_receipt'):
                    d.verify(None,r,raw,b'',{'confirm':self.confirm()},{},json.loads,None)

if __name__=='__main__': unittest.main()
