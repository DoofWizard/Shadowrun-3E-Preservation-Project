"""Synthetic threshold regression tests; no source or historical custody claims."""
import base64
import copy
import io
import json
import unittest
import zipfile
from inline_index_receipt import verify as verify_inline, blob, digest
from r3r_vehicle_threshold_receipt import (SOURCE, LABEL, ID, PATH, POINTER, HEADING, SCOPE,
    GROUPS, record_matches, binding_matches)
from validator import encoded
from blocker_triage import scan


def artifact(raw):
    return {'original_locator':'synthetic fixture','bytes_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)}


class ThresholdTests(unittest.TestCase):
    def setUp(self):
        self.record={'id':ID,'source':SOURCE['id'],'edition_scope':SCOPE,'printed_pages':LABEL,
            'pdf_pages':'208','content_class':['rule_exact'],'data':{
                'publication':{'title':'Rigger 3 Revised','publisher':'FanPro','catalog_number':'FanPro10662',
                    'edition':'Shadowrun Third Edition','source_pdf_sha256':SOURCE['sha256']},
                'source_location':{'printed_folio':None,'physical_pdf_page':208,
                    'heading':'Vehicle Condition Monitor','sheet':'Vehicle Record Sheet'},
                'vehicle_condition_monitor_thresholds':copy.deepcopy(GROUPS[HEADING])}}
        self.page={'pdf':208,'printed':None,'heading':'Vehicle Record Sheet','unnumbered_label':LABEL,
            'disposition':'mechanical','image_review':'synthetic'}
        self.field={'id':'thresholds','heading':HEADING,'class':'rule_exact','kind':'row','lineage':'sr3_effective',
                    'value':copy.deepcopy(GROUPS[HEADING])}
        self.binding={'path':PATH,'pointer':POINTER}
        self.sc,self.ic='a'*40,'b'*40
        self.raw=encoded(self.record); self.baseline=self.raw
        self.plan={'protocol':'sr3-gate/v1','status':'preflighted','source':SOURCE['id'],'pdf_sha256':SOURCE['sha256'],
            'path':PATH,'record_id':ID,'printed_pages':LABEL,'pdf_pages':'208','expected_blob_sha':blob(self.raw),
            'candidate_sha256':digest(self.raw),'immutable_sha256':'c'*64}
        self.confirm={**self.plan,'status':'verified','commit_sha':self.sc,'readback_blob_sha':blob(self.raw)}
        self.before={'id':SOURCE['id'],'source_pdf_sha256':SOURCE['sha256'],'catalog_number':'FanPro10662',
            'edition':'Shadowrun Third Edition','publisher':'FanPro','verified_semantic_records':[]}
        self.after=copy.deepcopy(self.before)
        self.after['verified_semantic_records'].append({'id':ID,'path':PATH,'range_printed':[],'range_pdf':[208,208],
            'original_printed_pages':LABEL,'content_class':'rule_exact','commit':self.sc,'blob':blob(self.raw),
            'baseline_sha256':digest(self.baseline),'candidate_sha256':digest(self.raw),'immutable_sha256':'c'*64,
            'original_source_sha256':SOURCE['sha256'],'gate':'verified','contiguous_advance':False})
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for n,v in {'journal/baseline.yml':self.baseline,'journal/candidate.yml':self.raw,
                        'journal/plan.json':encoded(self.plan),'journal/source-review.txt':b'synthetic',
                        'stage.json':b'{}'}.items(): z.writestr(n,v)
        self.zip=buf.getvalue()
        self.receipt={'status':'indexed','source':SOURCE['id'],'record_id':ID,'semantic_commit':self.sc,
            'semantic_blob':blob(self.raw),'index_commit':self.ic,'manifest_path':SOURCE['manifest'],
            'index_pointer':'/verified_semantic_records/0','index_commit_and_live_bytes_match':True,
            'prewrite_archive_sha256':digest(self.zip),'global_pages_advanced':0,'formal_acceptance':False,
            'new_distinct_mechanical_group':'vehicle-specific exact 10-box threshold positions','new_fields':5,
            'previous_prewrite_retrieved_byte_identically':True}
        self.transition={'status':'new_or_changed_verified_registration','index_commit':self.ic,
                         'index_parent':self.sc,'index_pointer':'/verified_semantic_records/0'}

    def verify(self, **changes):
        before,after=encoded(self.before),encoded(self.after)
        receipt={**self.receipt,'index_blob':blob(after),'source_verification_manifest_blob':blob(before)}
        class G:
            def read(_,path,ref=None):
                if path==PATH: return self.raw
                return {self.sc:before,self.ic:after}[ref]
        t={'index_commit':self.ic,'confirm':self.confirm,'plan':self.plan,'baseline_sha256':digest(self.baseline),
           'historical_index_receipt_artifact':artifact(encoded(receipt)),
           'historical_index_snapshot_artifact':artifact(after),'historical_prewrite_archive_artifact':artifact(self.zip),
           'prewrite_journal_artifact':{'baseline':artifact(self.baseline),'candidate':artifact(self.raw),'plan':artifact(encoded(self.plan))}}
        return verify_inline(G(),SOURCE['manifest'],{**t,**changes},self.transition)

    def test_positive_binding(self):
        self.assertTrue(binding_matches(SOURCE,self.page,self.field,self.binding))
        self.assertTrue(record_matches(SOURCE,PATH,self.record))

    def test_reject_changed_binding(self):
        for k,v in [('printed',206),('pdf',208.0),('heading','Other'),('image_review','')]:
            self.assertFalse(binding_matches(SOURCE,{**self.page,k:v},self.field,self.binding))
        for k,v in [('lineage','preserved_variant'),('value',{'boxes':10}),('kind','example')]:
            self.assertFalse(binding_matches(SOURCE,self.page,{**self.field,k:v},self.binding))
        self.assertFalse(binding_matches(SOURCE,self.page,self.field,{**self.binding,'pointer':'/summary'}))

    def test_reject_typed_threshold_or_wrong_source(self):
        r=copy.deepcopy(self.record);r['data']['vehicle_condition_monitor_thresholds']['light']=True
        self.assertFalse(record_matches(SOURCE,PATH,r))
        self.assertFalse(record_matches({**SOURCE,'edition':'SR2'},PATH,self.record))
        r=copy.deepcopy(self.record);r['data']['source_location']['printed_folio']=206
        self.assertFalse(record_matches(SOURCE,PATH,r))

    def test_positive_original_receipt_dispatch(self):
        self.assertEqual(self.verify()['schema'],'r3r-vehicle-threshold-physical-index-receipt/v1')
        self.assertFalse(self.verify()['formal_acceptance'])

    def test_missing_or_replaced_prewrite_zip(self):
        for v in (None,artifact(b'other')):
            with self.assertRaises(ValueError):self.verify(historical_prewrite_archive_artifact=v)

    def test_receipt_rejects_wrong_counts_or_credit(self):
        for k,v in [('new_fields',5.0),('global_pages_advanced',False),('formal_acceptance',True),
                    ('index_commit_and_live_bytes_match',1),('prewrite_archive_sha256','0'*64)]:
            old=self.receipt[k];self.receipt[k]=v
            with self.assertRaises(ValueError):self.verify()
            self.receipt[k]=old

    def test_reject_registration_tampering_and_unrelated_changes(self):
        old=copy.deepcopy(self.after)
        for k,v in [('range_printed',[206]),('range_pdf',[208.0,208]),('contiguous_advance',True),('candidate_sha256','0'*64)]:
            self.after['verified_semantic_records'][0][k]=v
            with self.assertRaises(ValueError):self.verify()
            self.after=copy.deepcopy(old)
        self.after['unrelated']='changed'
        with self.assertRaises(ValueError):self.verify()

    def test_triage_admits_path_but_not_missing_custody(self):
        review={'protocol':'sr3-expanded-acceptance/v1','source':SOURCE,'reviewer':'synthetic R','pages':[
            {**self.page,'fields':[self.field]}],'expected_printed_folios':[],'unrepresented_printed':[],
            'contradictions':[],'unresolved_fields':[]}
        e={'protocol':'sr3-expanded-acceptance/v1','custodian':None,'transactions':{PATH:{'confirm':self.confirm}}}
        codes={b['code'] for b in scan(review,{'thresholds':self.binding},e)['blockers']}
        self.assertNotIn('unnumbered_binding_requires_supported_source_local_path',codes)
        self.assertIn('missing_historical_prewrite_archive_artifact',codes)
        self.assertIn('independent_reviewer_and_custodian_required',codes)

if __name__=='__main__': unittest.main()
