"""Synthetic regression fixtures; no fabricated original custody."""
import base64
import copy
import json
import unittest
from inline_index_receipt import verify, blob, digest
from r3r_maintenance_receipt import MANIFEST, PATH, ID, KEY, SOURCE, SHA
from validator import encoded


def artifact(raw):
    return {'bytes_base64':base64.b64encode(raw).decode(), 'sha256':digest(raw), 'original_locator':'synthetic fixture'}


class MaintenanceReceiptTests(unittest.TestCase):
    def setUp(self):
        self.sc, self.ic, self.old = 'a'*40, 'b'*40, 'c'*40
        self.baseline, self.candidate, self.prior = b'baseline', b'candidate', b'predecessor'
        self.confirm = {'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':SHA,
                        'record_id':ID,'path':PATH,'printed_pages':'28-29','pdf_pages':'30-31',
                        'commit_sha':self.sc,'readback_blob_sha':blob(self.candidate),
                        'expected_blob_sha':blob(self.candidate),'candidate_sha256':digest(self.candidate),
                        'immutable_sha256':'e'*64}
        self.common = {'id':ID,'path':PATH,'range_printed':[28,29],'range_pdf':[30,31],
                       'content_class':'rule_exact','original_source_sha256':SHA,'gate':'verified','contiguous_advance':False}
        self.before = {'id':SOURCE,'source_pdf_sha256':SHA,'catalog_number':'FanPro10662',
                       'edition':'Shadowrun Third Edition','publisher':'FanPro','verified_semantic_records':[
                           {**self.common,'commit':self.old,'blob':blob(self.prior),'candidate_sha256':digest(self.prior)}]}
        self.after = copy.deepcopy(self.before)
        self.after['verified_semantic_records'][0] = {**self.common,'commit':self.sc,'blob':blob(self.candidate),
            'baseline_sha256':digest(self.baseline),'candidate_sha256':digest(self.candidate),'immutable_sha256':'e'*64}
        self.after[KEY] = {'prior_verified_registration':copy.deepcopy(self.before['verified_semantic_records'][0]),
            'current_commit':self.sc,'current_blob':blob(self.candidate),'source_verification_manifest_blob':blob(encoded(self.before)),
            'source_pdf_verification':'source_pdf_hash_verified','prewrite_journal_library_id':'fixture archive',
            'correction':'fixture correction','gate':'verified','new_record_count':0,'global_page_credit':0,
            'acceptance':'coverage_only','outstanding':'predecessor custody outstanding'}
        self.receipt = {'status':'indexed','source':SOURCE,'record_id':ID,'semantic_commit':self.sc,
            'semantic_blob':blob(self.candidate),'index_commit':self.ic,'manifest_path':MANIFEST,
            'index_commit_and_live_bytes_match':True,'source_verification_manifest_blob':blob(encoded(self.before)),
            'prewrite_journal_library_id':'fixture archive','global_pages_advanced':0,'commit_sha':self.ic}
        self.transition = {'status':'new_or_changed_verified_registration','index_commit':self.ic,
                           'index_parent':self.sc,'index_pointer':'/verified_semantic_records/0'}

    def run_it(self):
        before,after = encoded(self.before),encoded(self.after)
        r = {**self.receipt,'blob_sha':blob(after),'index_blob':blob(after)}
        t = {'index_commit':self.ic,'confirm':self.confirm,'baseline_sha256':digest(self.baseline),
             'prewrite_journal_artifact':{'baseline':artifact(self.baseline),'candidate':artifact(self.candidate)},
             'historical_index_receipt_artifact':artifact(json.dumps(r).encode()),
             'historical_index_snapshot_artifact':artifact(after)}
        owner = self
        class Git:
            def read(_,path,commit=None):
                if path == MANIFEST: return {owner.sc:before,owner.ic:after}[commit]
                if path == PATH: return {owner.old:owner.prior,owner.sc:owner.candidate,None:owner.candidate}[commit]
                raise AssertionError(path)
            def ancestor(_,old,new):
                if (old,new) != (owner.old,owner.sc): raise ValueError('bad predecessor ancestry')
        return verify(Git(),MANIFEST,t,self.transition)

    def test_positive_never_certifies_predecessor(self):
        r=self.run_it();self.assertEqual(r['schema'],'r3r-maintenance-replacement-index-receipt/v1')
        self.assertFalse(r['formal_acceptance']);self.assertFalse(r['predecessor_original_custody_certified'])

    def test_receipt_alias_and_literal_readback(self):
        for k,v in [('commit_sha','d'*40),('global_pages_advanced',False),('index_commit_and_live_bytes_match',1),
                    ('prewrite_journal_library_id','wrong'),('source_verification_manifest_blob','d'*40)]:
            old=self.receipt[k];self.receipt[k]=v
            with self.assertRaises(ValueError):self.run_it()
            self.receipt[k]=old

    def test_changed_predecessor_and_registration(self):
        self.after[KEY]['prior_verified_registration']['blob']='f'*40
        with self.assertRaises(ValueError):self.run_it()
        self.after[KEY]['prior_verified_registration']=copy.deepcopy(self.before['verified_semantic_records'][0])
        self.after['verified_semantic_records'][0]['range_pdf']=[30.0,31]
        with self.assertRaises(ValueError):self.run_it()

    def test_unrelated_change_and_wrong_pointer(self):
        self.after['unrelated']=True
        with self.assertRaises(ValueError):self.run_it()
        del self.after['unrelated'];self.transition['index_pointer']='/verified_semantic_records/1'
        with self.assertRaises(ValueError):self.run_it()

    def test_candidate_byte_change(self):
        self.candidate=b'tampered'
        with self.assertRaises(ValueError):self.run_it()


if __name__ == '__main__': unittest.main()
