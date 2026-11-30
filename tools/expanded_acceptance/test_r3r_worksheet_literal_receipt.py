"""Synthetic scope and original receipt schema tests; not historical evidence."""
import base64
import copy
import io
import json
import unittest
import zipfile
from unittest.mock import patch
from inline_index_receipt import verify as verify_inline, blob, digest
import r3r_worksheet_literal_receipt as m
from validator import encoded
from blocker_triage import scan


def art(raw):
    return {'original_locator':'synthetic fixture','bytes_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)}


class WorksheetLiteralTests(unittest.TestCase):
    def setUp(self):
        self.refs={p:('fixture '+p).encode() for p,_,_ in m.REFERENCES}
        self.pins=[(p,blob(self.refs[p]),r) for p,_,r in m.REFERENCES]
        self.record={'id':m.ID,'source':m.SOURCE['id'],'edition_scope':m.SCOPE,'printed_pages':m.LABEL,
            'pdf_pages':'208','content_class':['rule_exact'],'data':{
                'publication':{'title':'Rigger 3 Revised','publisher':'FanPro','catalog_number':'FanPro10662',
                    'edition':'Shadowrun Third Edition','source_pdf_sha256':m.SOURCE['sha256']},
                'source_location':{'printed_folio':None,'physical_pdf_page':208,'heading':'Vehicle Record Sheet'},
                **{p.rsplit('/',1)[1]:copy.deepcopy(m.GROUPS[h]) for h,p in m.POINTERS.items()},
                'maintenance_scope':m.MAINTENANCE_SCOPE,'disposition':m.DISPOSITION,
                'existing_bindings':[dict(path=p,blob=b,relation=r) for p,b,r in self.pins]}}
        self.page={'pdf':208,'printed':None,'heading':'Vehicle Record Sheet','unnumbered_label':m.LABEL,
            'disposition':'mechanical','image_review':'synthetic'}
        self.sc,self.ic='a'*40,'b'*40
        self.raw=encoded(self.record)
        self.plan={'protocol':'sr3-gate/v1','status':'preflighted','source':m.SOURCE['id'],'pdf_sha256':m.SOURCE['sha256'],
            'path':m.PATH,'record_id':m.ID,'printed_pages':m.LABEL,'pdf_pages':'208','expected_blob_sha':blob(self.raw),
            'candidate_sha256':digest(self.raw),'immutable_sha256':'c'*64}
        self.confirm={**self.plan,'status':'verified','commit_sha':self.sc,'readback_blob_sha':blob(self.raw)}
        self.before={'id':m.SOURCE['id'],'source_pdf_sha256':m.SOURCE['sha256'],'catalog_number':'FanPro10662',
            'edition':'Shadowrun Third Edition','publisher':'FanPro','verified_semantic_records':[]}
        self.after=copy.deepcopy(self.before)
        self.after['verified_semantic_records'].append({'id':m.ID,'path':m.PATH,'range_printed':[],'range_pdf':[208,208],
            'original_printed_pages':m.LABEL,'content_class':'rule_exact','commit':self.sc,'blob':blob(self.raw),
            'baseline_sha256':digest(self.raw),'candidate_sha256':digest(self.raw),'immutable_sha256':'c'*64,
            'original_source_sha256':m.SOURCE['sha256'],'gate':'verified','contiguous_advance':False})
        self.stage={'status':'staged','journal':'journal','baseline_sha256':digest(self.raw),'plan':self.plan}
        self.overrides={}

    def fields(self):
        for h,p in m.POINTERS.items():
            yield {'id':h,'heading':h,'class':'rule_exact','kind':'row','lineage':'sr3_effective','value':copy.deepcopy(m.GROUPS[h])},{'path':m.PATH,'pointer':p}

    def verify(self, **changes):
        before,after=encoded(self.before),encoded(self.after)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for n,v in {'journal/baseline.yml':self.raw,'journal/candidate.yml':self.raw,
                        'journal/plan.json':encoded(self.plan),'journal/source-review.txt':b'synthetic',
                        'stage.json':encoded(self.stage)}.items(): z.writestr(n,v)
        raw=buf.getvalue()
        receipt={'status':'indexed','source':m.SOURCE['id'],'record_id':m.ID,'semantic_commit':self.sc,
            'semantic_blob':blob(self.raw),'index_commit':self.ic,'manifest_path':m.SOURCE['manifest'],
            'index_pointer':'/verified_semantic_records/0','index_commit_and_live_bytes_match':True,
            'prewrite_archive_sha256':digest(raw),'global_pages_advanced':0,'formal_acceptance':False,
            'new_source_literal_groups':3,'new_effective_mechanical_fields':0,'manifest_sha256':digest(after),
            'previous_prewrite_retrieved_byte_identically':True,'index_blob':blob(after),
            'source_verification_manifest_blob':blob(before),**self.overrides}
        class G:
            def read(_,path,ref=None):
                if path==m.PATH: return self.raw
                if path in self.refs: return self.refs[path]
                return {self.sc:before,self.ic:after}[ref]
        t={'index_commit':self.ic,'confirm':self.confirm,'plan':self.plan,'baseline_sha256':digest(self.raw),
           'historical_index_receipt_artifact':art(encoded(receipt)),
           'historical_index_snapshot_artifact':art(after),'historical_prewrite_archive_artifact':art(raw),
           'prewrite_journal_artifact':{'baseline':art(self.raw),'candidate':art(self.raw),'plan':art(encoded(self.plan))}}
        transition={'status':'new_or_changed_verified_registration','index_commit':self.ic,
                    'index_parent':self.sc,'index_pointer':'/verified_semantic_records/0'}
        with patch.object(m,'REFERENCES',self.pins):
            return verify_inline(G(),m.SOURCE['manifest'],{**t,**changes},transition)

    def test_exact_three_fields(self):
        with patch.object(m,'REFERENCES',self.pins):
            self.assertTrue(m.record_matches(m.SOURCE,m.PATH,self.record))
        for f,b in self.fields():
            self.assertTrue(m.binding_matches(m.SOURCE,self.page,f,b))
            self.assertFalse(m.binding_matches(m.SOURCE,{**self.page,'printed':206},f,b))
            self.assertFalse(m.binding_matches(m.SOURCE,self.page,f,{**b,'pointer':'/summary'}))
            self.assertFalse(m.binding_matches(m.SOURCE,self.page,{**f,'value':None},b))

    def test_na_not_numeric_zero(self):
        self.record['data']['monitor_modifiers_literal'][0]['speed_rating_reduction_percent']=0
        with patch.object(m,'REFERENCES',self.pins):
            self.assertFalse(m.record_matches(m.SOURCE,m.PATH,self.record))

    def test_positive_receipt(self):
        self.assertEqual(self.verify()['schema'],'r3r-vehicle-worksheet-literal-index-receipt/v1')
        self.assertFalse(self.verify()['formal_acceptance'])

    def test_reject_credit_and_bad_snapshot(self):
        for k,v in [('new_source_literal_groups',3.0),('new_effective_mechanical_fields',1),
                    ('formal_acceptance',True),('manifest_sha256','0'*64)]:
            self.overrides={k:v}
            with self.assertRaises(ValueError): self.verify()

    def test_reject_missing_zip_and_stage(self):
        with self.assertRaises(ValueError): self.verify(historical_prewrite_archive_artifact=None)
        self.stage['status']='preflighted'
        with self.assertRaises(ValueError): self.verify()

    def test_reject_changed_reference(self):
        self.refs[next(iter(self.refs))]=b'changed'
        with self.assertRaises(ValueError): self.verify()

    def test_reject_false_registration(self):
        self.after['verified_semantic_records'][0]['range_printed']=[206]
        with self.assertRaises(ValueError): self.verify()

    def test_triage_preserves_custody_requirement(self):
        fields,bindings=zip(*self.fields())
        review={'protocol':'sr3-expanded-acceptance/v1','source':m.SOURCE,'reviewer':'synthetic R','pages':[
            {**self.page,'fields':list(fields)}],'expected_printed_folios':[],'unrepresented_printed':[],
            'contradictions':[],'unresolved_fields':[]}
        e={'protocol':'sr3-expanded-acceptance/v1','custodian':None,'transactions':{m.PATH:{'confirm':self.confirm}}}
        codes={b['code'] for b in scan(review,{f['id']:b for f,b in zip(fields,bindings)},e)['blockers']}
        self.assertNotIn('unnumbered_binding_requires_supported_source_local_path',codes)
        self.assertIn('missing_historical_prewrite_archive_artifact',codes)
        self.assertIn('independent_reviewer_and_custodian_required',codes)

if __name__=='__main__': unittest.main()
