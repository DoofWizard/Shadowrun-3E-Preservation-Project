"""Synthetic regression tests only; original archive custody is separate."""
import copy
import json
import unittest
from r3r_replacement_receipts import BODY, GRID, SHA, SOURCE, SPECS, REGS, blob, sha, verify


def fixture(path):
    key, printed, pdf = SPECS[path]
    p = {'old_semantic':'1'*40, 'semantic':'2'*40, 'old_index':'3'*40, 'index':'4'*40}
    rid = 'synthetic.same-record'
    old_c, new_c, archive = b'old candidate', b'new candidate', b'prewrite archive'
    def reg(raw, commit):
        c = {'path':path, 'record_id':rid, 'source':SOURCE, 'pdf_sha256':SHA, 'protocol':'sr3-gate/v1',
             'status':'verified', 'commit_sha':commit, 'expected_blob_sha':blob(raw), 'readback_blob_sha':blob(raw),
             'candidate_sha256':sha(raw), 'immutable_sha256':'a'*64}
        return {'id':rid, 'path':path, 'range_printed':printed, 'range_pdf':pdf, 'content_class':'rule_exact',
                'commit':commit, 'blob':blob(raw), 'gate':'verified', 'original_source_sha256':SHA,
                'candidate_sha256':sha(raw), 'immutable_sha256':'a'*64, 'contiguous_advance':False},c
    old, oc = reg(old_c,p['old_semantic']); new,nc = reg(new_c,p['semantic'])
    encode = lambda x:json.dumps(x,sort_keys=True).encode()
    prior = {'id':SOURCE, 'source_pdf_sha256':SHA, 'catalog_number':'FanPro10662', 'publisher':'FanPro',
             'edition':'Shadowrun Third Edition', REGS:[old]}
    earlier = encode(prior); prior[REGS].append({'id':'unrelated','path':'other'})
    parent = encode(prior); p.update(before_blob=blob(parent),old_index_blob=blob(earlier))
    after = copy.deepcopy(prior); after[REGS][0]=new
    after[key]={'prior_verified_registration':old,'prior_index_commit':p['old_index'],'prior_index_blob':p['old_index_blob'],
                'current_commit':p['semantic'],'current_blob':blob(new_c),'source_verification_manifest_blob':p['before_blob'],
                'prewrite_archive_sha256':sha(archive),'gate':'verified','new_record_count':0,'global_page_credit':0}
    output=encode(after); p['after_blob']=blob(output)
    if path == BODY:
        receipt={'semantic_commit':p['semantic'],'semantic_blob':blob(new_c),'semantic_exact_historical_and_live_readback':True,
                 'manifest_before':p['before_blob'],'index_commit':p['index'],'index_blob':p['after_blob'],
                 'index_exact_historical_and_live_readback':True,'registrations_before':2,'registrations_after':2,
                 'prior_registration_preserved':True,'global_page_credit':0,'prewrite_archive_sha256':sha(archive)}
    else:
        receipt={'commit_sha':p['index'],'blob_sha':p['after_blob'],'historical_live_readback_equal':True,'registration_count':2,
                 'new_registrations':0,'semantic_commit':p['semantic'],'semantic_blob':blob(new_c)}
    return [receipt,{'index_commit':p['old_index'],'index_blob':p['old_index_blob']},parent,output,earlier,old_c,new_c,oc,nc,archive],p


class ReplacementTests(unittest.TestCase):
    def test_both_layouts(self):
        for path in (BODY, GRID):
            a,p=fixture(path); self.assertFalse(verify(*a,pins=p,parse=json.loads)['formal_acceptance'])
    def test_typed_count(self):
        for path in (BODY, GRID):
            a,p=fixture(path); a[0]['global_page_credit' if path==BODY else 'new_registrations']=False
            with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_predecessor_required(self):
        a,p=fixture(BODY);a[7]={}
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_archive_mutation(self):
        a,p=fixture(GRID);a[9]+=b'changed'
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_unrelated_change(self):
        a,p=fixture(BODY);m=json.loads(a[3]);m[REGS][1]['path']='different';a[3]=json.dumps(m).encode();p['after_blob']=blob(a[3]);a[0]['index_blob']=p['after_blob']
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_wrong_source(self):
        a,p=fixture(GRID);a[8]['pdf_sha256']='0'*64
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_old_receipt_pin(self):
        a,p=fixture(BODY);a[1]['index_commit']='0'*40
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)
    def test_missing_preserved_history(self):
        a,p=fixture(GRID);m=json.loads(a[3]);del m[SPECS[GRID][0]];a[3]=json.dumps(m).encode();p['after_blob']=blob(a[3]);a[0]['blob_sha']=p['after_blob']
        with self.assertRaises(ValueError):verify(*a,pins=p,parse=json.loads)


if __name__ == '__main__':
    unittest.main()
