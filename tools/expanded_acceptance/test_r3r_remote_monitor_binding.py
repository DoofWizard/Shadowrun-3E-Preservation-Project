"""Adversarial tests for the narrowly pinned revised signal-monitor page reference."""
import copy
import json
import unittest
from unittest.mock import patch
import r3r_remote_sheet as m
from core_equivalence import git_blob
from blocker_triage import scan, PROTOCOL
from test_r3r_remote_sheet import fields


class MonitorBindingTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(m.SOURCE)
        self.page = {'pdf': 209, 'printed': None, 'heading': m.HEADING,
            'unnumbered_label': m.LABEL, 'disposition': 'mechanical',
            'image_review': 'synthetic fixture', 'fields': fields()}
        self.field = self.page['fields'][3]
        self.binding = {'mode': 'source_local', 'path': m.MONITOR_PATH,
            'pointer': m.MONITOR_POINTER, 'relation': m.MONITOR_RELATION}
        self.record = {'id': m.MONITOR_ID, 'source': self.source['id'],
            'edition_scope': m.MONITOR_SCOPE, 'printed_pages': '38', 'pdf_pages': '40',
            'content_class': ['rule_exact'], 'data': {
                'provenance': {'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                    'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                    'source_pdf_sha256': self.source['sha256']},
                'monitor': {'thresholds_in_filled_boxes': {'light': 1, 'moderate': 3, 'serious': 6},
                    'applies_to_channels': list(m.MONITOR['channels'])},
                'reuse': {'path': m.MONITOR_BASE_PATH, 'blob': m.MONITOR_BASE_BLOB,
                    'retained_fields': list(m.MONITOR_RETAINED)}}}
        self.proof = {'relation': m.MONITOR_RELATION, 'source_id': self.source['id'],
            'source_sha256': self.source['sha256'], 'source_field_id': self.field['id'],
            'worksheet_printed': None, 'worksheet_pdf': 209, 'target_printed': 38,
            'target_pdf': 40, 'target_path': m.MONITOR_PATH, 'target_blob': m.MONITOR_BLOB,
            'retained_base_path': m.MONITOR_BASE_PATH, 'retained_base_blob': m.MONITOR_BASE_BLOB,
            'normalized_worksheet_value': copy.deepcopy(m.MONITOR),
            'all_diagram_fields_compared': True, 'preserve_p38_conditions_and_legacy_scope': True,
            'legacy_record_is_not_formally_accepted_by_this_binding': True,
            'reviewer': 'synthetic review', 'worksheet_image_review': 'synthetic PDF209',
            'p38_image_review': 'synthetic PDF40'}

    def test_exact_binding(self):
        self.assertTrue(m.inventory(self.source, self.page))
        self.assertTrue(m.monitor_binding(self.source, self.page, self.field, self.binding))
        self.assertTrue(m.monitor_record(self.source, self.binding['path'], self.record))
        self.assertTrue(m.monitor_comparison(self.source, self.field, self.proof, 'synthetic review', 'synthetic custodian'))

    def test_wrong_binding_rejected(self):
        for k,v in [('path',m.MONITOR_BASE_PATH), ('pointer','/data/reuse'), ('mode',m.MODE), ('relation','exact_restatement')]:
            self.assertFalse(m.monitor_binding(self.source,self.page,self.field,{**self.binding,k:v}))
        for k,v in [('pdf',208),('printed',206),('heading','Vehicle Record Sheet')]:
            self.assertFalse(m.monitor_binding(self.source,{**self.page,k:v},self.field,self.binding))
        for k,v in [('class','rule_procedure'),('lineage','sr2_unsuperseded'),('heading','Flux Ranges')]:
            self.assertFalse(m.monitor_binding(self.source,self.page,{**self.field,k:v},self.binding))
        for k in m.SOURCE:
            self.assertFalse(m.monitor_binding({**self.source,k:'wrong'},self.page,self.field,self.binding))
        v = copy.deepcopy(self.field); v['value']['boxes']=10.0
        self.assertFalse(m.monitor_binding(self.source,self.page,v,self.binding))

    def test_wrong_record_provenance_and_retained_mechanics_rejected(self):
        for k,v in [('source','source.r3'),('printed_pages','209'),('pdf_pages','209'),('edition_scope','SR2'),('content_class',['rule_procedure'])]:
            self.assertFalse(m.monitor_record(self.source,m.MONITOR_PATH,{**self.record,k:v}))
        for section,k,v in [('provenance','source_pdf_sha256','bad'),('monitor','thresholds_in_filled_boxes',{'light':1,'moderate':3,'serious':5}),('reuse','retained_fields',['10 boxes per channel']),('reuse','blob','0'*40)]:
            r=copy.deepcopy(self.record);r['data'][section][k]=v
            self.assertFalse(m.monitor_record(self.source,m.MONITOR_PATH,r))

    def test_missing_or_substituted_comparison_rejected(self):
        for k in self.proof:
            p=copy.deepcopy(self.proof); del p[k]
            self.assertFalse(m.monitor_comparison(self.source,self.field,p,'synthetic review','synthetic custodian'), k)
        for k,v in [('target_printed',39),('worksheet_pdf',208),('target_blob','0'*40),('retained_base_blob','0'*40),('reviewer','other'),('all_diagram_fields_compared',False),('legacy_record_is_not_formally_accepted_by_this_binding',False)]:
            self.assertFalse(m.monitor_comparison(self.source,self.field,{**self.proof,k:v},'synthetic review','synthetic custodian'))
        self.assertFalse(m.monitor_comparison(self.source,self.field,self.proof,'synthetic review','synthetic review'))

    def test_byte_pins_and_record_identity(self):
        base=b'{"synthetic":true}'
        base_blob=git_blob(base)
        r=copy.deepcopy(self.record); r['data']['reuse']['blob']=base_blob
        raw=json.dumps(r).encode(); target_blob=git_blob(raw)
        p={**self.proof,'target_blob':target_blob,'retained_base_blob':base_blob}
        class G:
            def __init__(self):self.files={m.MONITOR_PATH:raw,m.MONITOR_BASE_PATH:base}
            def read(self,path):return self.files[path]
        g=G()
        with patch.object(m,'MONITOR_BLOB',target_blob),patch.object(m,'MONITOR_BASE_BLOB',base_blob):
            args=(g,self.source,self.page,self.field,self.binding,r,p,'synthetic review','synthetic custodian')
            self.assertTrue(m.monitor_value_matches(*args))
            g.files[m.MONITOR_BASE_PATH]+=b' ';self.assertFalse(m.monitor_value_matches(*args))
            g.files[m.MONITOR_BASE_PATH]=base;g.files[m.MONITOR_PATH]+=b' ';self.assertFalse(m.monitor_value_matches(*args))
            g.files[m.MONITOR_PATH]=raw; r['headline']='altered';self.assertFalse(m.monitor_value_matches(*args))

    def test_triage_retains_original_archive_requirement(self):
        r={'protocol':PROTOCOL,'source':self.source,'reviewer':'synthetic review','pages':[self.page],
           'unresolved_fields':[],'unrepresented_printed':[],'expected_printed_folios':[],'contradictions':[]}
        e={'protocol':PROTOCOL,'custodian':'synthetic custodian','transactions':{}}
        b={self.field['id']:self.binding}
        codes={x['code'] for x in scan(r,b,e)['blockers']}
        self.assertIn('no_accepted_transaction_evidence',codes)
        self.assertIn('r3r_remote_sheet_monitor_cross_page_evidence_required',codes)
        self.assertIn('physical_page_coverage_unproven',codes)
        self.assertNotIn('unnumbered_binding_requires_supported_source_local_path',codes)
        e['worksheet_cross_page_comparisons']={self.field['id']:self.proof}
        codes={x['code'] for x in scan(r,b,e)['blockers']}
        self.assertNotIn('r3r_remote_sheet_monitor_cross_page_evidence_required',codes)
        self.assertIn('no_accepted_transaction_evidence',codes)


if __name__=='__main__': unittest.main()
