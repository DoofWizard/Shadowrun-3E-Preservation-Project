"""Synthetic adversarial fixtures; optional private real archive integration."""
import copy
import io
import os
import unittest
import zipfile
from pathlib import Path

from r3r_chassis_chain import (archive, append_transition, attest, bind_chain, scope,
    verify_chain, Git, SOURCE, PATH, MP, SID, PDF, RID, KEY, SEM, IDX, LAYOUT, sha)
from validator import artifact
from test_validator import art


class ChassisChainTests(unittest.TestCase):
    def setUp(self):
        self.prior={'id':RID,'path':PATH,'commit':SEM[0],'blob':'a'*40,'gate':'verified'}
        self.before={'verified_semantic_records':[{} for _ in range(100)]+[self.prior]}
        self.expected={'prior_verified_registration':self.prior,'current_commit':SEM[1],'current_blob':'b'*40,'gate':'verified','global_page_credit':0}
        self.after={**self.before,KEY:self.expected}
        # JSON is YAML; use actual prefix-preserving block YAML for append tests.
        import yaml
        self.dump=lambda x:yaml.safe_dump(x,sort_keys=False).encode()
        self.old=self.dump(self.before)
        self.new=self.old+self.dump({KEY:self.expected})
        self.history=[{'semantic_commit':s,'index_commit':i} for s,i in zip(SEM,IDX)]
        self.att={'protocol':'sr3-r3r-chassis-chain-review/v1','source':SID,'source_sha256':PDF,'edition':'SR3','publisher':'FanPro','catalog':'FanPro10662','path':PATH,'record_id':RID,'printed_pages':'108-109','pdf_pages':'110-111','revisions':self.history,'original_successor_index_snapshot_sha256':'d'*64,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,'nested_text_reviewed':True,'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,'snapshot_original_custody_verified':True,'current_source_local_version_controls':True,'reviewer':'Synthetic independent','original_review_locator':'Synthetic only'}

    def test_source_scope_exact(self):
        self.assertTrue(scope(SOURCE,PATH))
        for k in SOURCE:
            self.assertFalse(scope({**SOURCE,k:None},PATH))
        self.assertFalse(scope(SOURCE,'rules/other.yml'))

    def test_archive_exact_members_and_pin(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('journal/',''); z.writestr('journal/plan.json','{}')
        raw=b.getvalue()
        self.assertEqual(archive(raw,sha(raw),'journal/',('journal/plan.json',)),{'journal/plan.json':b'{}'})
        for pin,names in (('0'*64,('journal/plan.json',)),(sha(raw),('journal/other.json',)),(sha(raw),())):
            with self.assertRaises(ValueError): archive(raw,pin,'journal/',names)

    def test_append_and_no_unrelated_changes(self):
        append_transition(self.old,self.new,self.new,self.prior,self.expected)
        append_transition(self.old,self.new,self.new+b'other: true\n',self.prior,self.expected)
        for bad in (self.old,self.new+b'other: true\n',self.dump({**self.after,'other':1})):
            with self.assertRaises(ValueError): append_transition(self.old,bad,self.new,self.prior,self.expected)
        bad=copy.deepcopy(self.after);bad[KEY]['current_blob']='c'*40
        with self.assertRaises(ValueError): append_transition(self.old,self.new,self.dump(bad),self.prior,self.expected)

    def test_duplicate_or_mutated_predecessor(self):
        for change in ({'duplicate':self.prior},{'duplicate':{**self.prior,'commit':SEM[1],'blob':'b'*40}}):
            with self.assertRaises(ValueError): append_transition(self.old,self.new,self.new+self.dump(change),self.prior,self.expected)
        bad=copy.deepcopy(self.after);bad['verified_semantic_records'][100]['gate']='pending'
        with self.assertRaises(ValueError): append_transition(self.old,self.new,self.dump(bad),self.prior,self.expected)

    def test_independent_attestation_requires_all_exact_claims(self):
        attest(self.att,self.history,'d'*64,'inventory','custodian')
        for k in self.att:
            invalid=dict(self.att);del invalid[k]
            with self.subTest(k=k),self.assertRaises(ValueError): attest(invalid,self.history,'d'*64,'inventory','custodian')
        for edit in ({'reviewer':' INVENTORY '},{'reviewer':'custodian'},{'snapshot_original_custody_verified':1},{'revisions':self.history[::-1]},{'edition':'SR2'}):
            with self.assertRaises(ValueError): attest({**self.att,**edit},self.history,'d'*64,'inventory','custodian')

    def test_missing_original_snapshot_or_attestation_blocks(self):
        with self.assertRaisesRegex(ValueError,'chassis_original_successor_index_snapshot_required'):
            bind_chain(None,SOURCE,PATH,{'layout':LAYOUT},'inventory','custodian',artifact)
        with self.assertRaisesRegex(ValueError,'chassis_independent_review_required'):
            bind_chain(None,SOURCE,PATH,{'layout':LAYOUT,'original_successor_index_snapshot':art(b'fake')},'inventory','custodian',artifact)
        with self.assertRaisesRegex(ValueError,'chassis_original_successor_index_snapshot_mismatch'):
            bind_chain(None,SOURCE,PATH,{'layout':LAYOUT,'original_successor_index_snapshot':art(b'fake'),'independent_attestation':art(b'{}'),'original_archives':[art(b'a')]*4},'inventory','custodian',artifact)

    def test_triage_distinguishes_missing_original_snapshot_and_review(self):
        from blocker_triage import scan
        from test_blocker_triage import TriageTests
        f=TriageTests();f.setUp();f.review['source']=SOURCE.copy();f.bindings['a']['path']=PATH
        f.evidence['transactions']={PATH:{'layout':LAYOUT,'original_archives':[art(b'fake')]*4}}
        codes={x['code'] for x in scan(f.review,f.bindings,f.evidence)['blockers']}
        self.assertIn('chassis_original_successor_index_snapshot_required',codes)
        self.assertIn('chassis_independent_review_required',codes)
        self.assertIn('chassis_artifact_pin_mismatch:chassis_original_archive_0',codes)
        f.evidence['transactions'][PATH]=f.tx
        codes={x['code'] for x in scan(f.review,f.bindings,f.evidence)['blockers']}
        self.assertIn('chassis_two_original_revisions_required',codes)

    @unittest.skipUnless(os.environ.get('SR3_CHASSIS_REAL_ARCHIVES_DIR') and os.environ.get('SR3_CHASSIS_GIT_HEAD'),'private original inputs not supplied')
    def test_real_original_chain_remains_blocked_for_custody(self):
        p=Path(os.environ['SR3_CHASSIS_REAL_ARCHIVES_DIR'])
        names=('FanPro10662-chassis-selection-prewrite-20261125-1402.zip','FanPro10662-chassis-selection-confirmed-20261125-1402.zip','Rigger3Revised-2026-11-26-chassis-selection-prewrite.zip','Rigger3Revised-2026-11-26-chassis-selection-confirmed.zip')
        a=[(p/n).read_bytes() for n in names]
        g=Git(Path(__file__).resolve().parents[2],os.environ['SR3_CHASSIS_GIT_HEAD'])
        r=verify_chain(g,SOURCE,a)
        self.assertEqual(r['status'],'consistent_original_chassis_chain')
        self.assertFalse(r['formal_acceptance']);self.assertFalse(r['independent_custody_verified'])
        self.assertFalse(r['revisions'][1]['original_index_snapshot_archived'])
        with self.assertRaises(ValueError): verify_chain(g,SOURCE,a[::-1])


if __name__=='__main__': unittest.main()
