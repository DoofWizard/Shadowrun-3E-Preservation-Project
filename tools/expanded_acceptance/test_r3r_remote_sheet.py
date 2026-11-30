"""Focused synthetic tests for the source-pinned physical worksheet adapter."""
import copy
import unittest
from r3r_remote_sheet import (SOURCE, LABEL, HEADING, MODE, RELATION, GROUPS,
    MONITOR, MONITOR_HEADING, inventory, core_binding, core_value_matches)
import test_core_equivalence as fixtures
from core_equivalence import CORE_MANIFEST, CORE_QUEUE, CORE_RECEIPT, git_blob, verify, Blocked
import json


def fields():
    return [{'id': 'pdf209-'+str(i), 'heading': h, 'class': 'rule_exact',
             'kind': 'row', 'lineage': 'sr3_effective', 'value': copy.deepcopy(v)}
            for i,(h,v) in enumerate([(h,g[4]) for h,g in GROUPS.items()] + [(MONITOR_HEADING,MONITOR)])]


def comparison(f):
    return {'relation': RELATION, 'source_printed': None, 'worksheet_reference_only': True,
            'preserve_core_conditions_without_weakening': True,
            'normalized_worksheet_value': copy.deepcopy(f['value']), 'rule_scope': 'core_procedure_controls',
            'conditions': 'core_conditions_preserved', 'exceptions': 'core_exceptions_preserved',
            'units': 'identical', 'optional_status': 'core_status_preserved'}


class RemoteSheetTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(SOURCE)
        self.page = {'pdf': 209, 'printed': None, 'heading': HEADING,
                     'unnumbered_label': LABEL, 'disposition': 'mechanical',
                     'image_review': 'synthetic fixture', 'fields': fields()}

    def case(self, f):
        path,rid,group,ptr,_,actual = GROUPS[f['heading']]
        b = {'mode': MODE, 'path': path, 'pointer': ptr,
             'core_obligation': 'obligation.'+rid+'.'+group.split('/')[-1]}
        return b,rid,group,copy.deepcopy(actual),comparison(f)

    def test_all_three_valid_bindings(self):
        self.assertTrue(inventory(self.source, self.page))
        for f in self.page['fields'][:3]:
            self.assertTrue(core_value_matches(self.source, self.page, f, *self.case(f)))

    def test_missing_monitor_or_duplicate_rejected(self):
        self.page['fields'].pop()
        self.assertFalse(inventory(self.source, self.page))
        self.page['fields'].append(copy.deepcopy(self.page['fields'][0]))
        self.assertFalse(inventory(self.source, self.page))

    def test_wrong_identity(self):
        for k in SOURCE:
            self.assertFalse(inventory({**self.source,k:'wrong'},self.page))
        for k,v in [('pdf',208),('pdf','209'),('printed',206),('heading','wrong'),('unnumbered_label','wrong'),('image_review',''),('disposition','zero_rules')]:
            self.assertFalse(inventory(self.source,{**self.page,k:v}))

    def test_bad_normalized_numeric_type_or_row(self):
        f=self.page['fields'][0]
        f['value'][0]['range_m']=250.0
        self.assertFalse(inventory(self.source,self.page))
        self.assertFalse(core_binding(self.source,self.page,f,self.case(f)[0]))

    def test_wrong_target_and_scope(self):
        f=self.page['fields'][1]; b,rid,group,actual,c=self.case(f)
        for k,v in [('pointer','/data/subscriber_list/capacity_formula'),('path','rules/other.yml'),('core_obligation','obligation.fake'),('mode','source_local')]:
            self.assertFalse(core_binding(self.source,self.page,f,{**b,k:v}))
        for k,v in [('worksheet_reference_only',False),('preserve_core_conditions_without_weakening',False),('conditions','identical'),('exceptions','none'),('units','other'),('source_printed',206),('normalized_worksheet_value',{'deck_rating_multiplier':2})]:
            self.assertFalse(core_value_matches(self.source,self.page,f,b,rid,group,actual,{**c,k:v}))
        self.assertFalse(core_value_matches(self.source,self.page,f,b,rid,group,'same-ish',c))
        c.pop('source_printed'); self.assertFalse(core_value_matches(self.source,self.page,f,b,rid,group,actual,c))

    def test_monitor_not_core_equivalence(self):
        self.assertFalse(core_binding(self.source,self.page,self.page['fields'][3],self.case(self.page['fields'][0])[0]))

    def test_existing_core_verifier_retains_independence_and_exact_receipt_checks(self):
        fixture=fixtures.CoreEquivalenceTests();fixture.setUp()
        f=self.page['fields'][1]; b,rid,group,actual,c=self.case(f)
        fixture.record.update(id=rid,data={'subscriber_list':{'active_control_limit':actual}})
        path=b['path']; raw=fixtures.dump(fixture.record)
        fixture.git.bytes[(fixture.commit,path)]=raw; fixture.git.bytes[(fixture.git.head,path)]=raw
        fixture.manifest['postscan_verified_mechanics_recovery']['verified_semantic_records']=[{'id':rid,'path':path,'blob':git_blob(raw),'gate':'verified'}]
        fixture.queue['core_acceptance_inventory']['bindings']={b['core_obligation']:{'record_id':rid,'record_pointer':group}}
        mr,qr=fixtures.dump(fixture.manifest),fixtures.dump(fixture.queue)
        fixture.git.bytes[(fixture.commit,CORE_MANIFEST)]=mr;fixture.git.bytes[(fixture.commit,CORE_QUEUE)]=qr
        fixture.receipt['assessment'].update(manifest_blob=git_blob(mr),closure_queue_blob=git_blob(qr))
        rr=json.dumps(fixture.receipt).encode();fixture.git.bytes[(fixture.commit,CORE_RECEIPT)]=rr
        fixture.proof['receipt_blob']=git_blob(rr)
        c.update(source_field_id=f['id'],core_obligation=b['core_obligation'],source_id=self.source['id'],source_sha256=self.source['sha256'],core_source_sha256=fixture.proof['original_pdf_sha256'],source_pdf=209,original_heading=f['heading'],lineage=f['lineage'],accepted_core_group_pointer=group,reviewed_subfield_pointer=b['pointer'],core_group_original_review='synthetic group',reviewer='fixture reviewer three',source_image_review='synthetic sheet',core_image_review='synthetic core')
        fixture.proof['comparisons']={f['id']:c}
        args=(fixture.git,self.source,f,self.page,b,fixture.proof,'fixture reviewer one','fixture custodian')
        r=verify(*args);self.assertEqual(r['status'],'CORE_REMOTE_SHEET_REFERENCE_CANDIDATE');self.assertFalse(r['formal_acceptance'])
        c['reviewer']='fixture custodian'
        with self.assertRaises(Blocked):verify(*args)
        c['reviewer']='fixture reviewer three';fixture.git.bytes[(fixture.git.head,path)]+=b'\n'
        with self.assertRaises(Blocked):verify(*args)


if __name__=='__main__':unittest.main()
