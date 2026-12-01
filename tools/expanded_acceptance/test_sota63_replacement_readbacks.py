"""Synthetic regressions for the two exact retained replacement schemas."""
import base64
import copy
import json
import unittest

from inline_index_receipt import blob, digest, verify
from sota63_replacement_readbacks import MANIFEST, SOURCE, PDF_SHA, SCOPES, PROTECTIVE, PSYCHOMETRY
from validator import parse, ptr


def raw(obj):
    return json.dumps(obj, sort_keys=True).encode()


def artifact(data):
    return dict(original_locator='synthetic', sha256=digest(data), bytes_base64=base64.b64encode(data).decode())


class FakeGit:
    head = 'f'*40
    old, parent, semantic, index = ('a'*40,'b'*40,'c'*40,'d'*40)

    def __init__(self, path, prior, candidate, before, after):
        self.path = path
        self.data = {(path, self.old): prior, (path, self.parent): prior,
                     (path, self.semantic): candidate, (path, self.index): candidate,
                     (MANIFEST, self.semantic): before, (MANIFEST, self.index): after}
        self.parents = {self.semantic: self.parent, self.index: self.semantic}

    def read(self, path, commit):
        return self.data[path, commit]

    def changed(self, path, commit):
        if (path, commit) not in ((self.path,self.semantic),(MANIFEST,self.index)):
            raise ValueError('unexpected changed path')

    def ancestor(self, older, newer):
        if older not in (self.old,self.parent,self.semantic,self.index) or newer not in (self.parent,self.semantic,self.index,self.head):
            raise ValueError('not ancestor')

    def run(self, *args):
        if args[:3] != ('rev-list','--parents','-n'):
            raise ValueError('unexpected command')
        return (args[-1]+' '+self.parents[args[-1]]+'\n').encode()


class ReplacementTests(unittest.TestCase):
    def fixture(self, path=PROTECTIVE, flat=False):
        rid,p,q,cls = SCOPES[path]
        pstr,qstr = f'{p[0]}-{p[1]}',f'{q[0]}-{q[1]}'
        rec = dict(id=rid,source=SOURCE,content_class=[cls],printed_pages=pstr,pdf_pages=qstr,data={'x':2})
        prior,candidate = raw(dict(rec,data={'x':1})),raw(rec)
        entry = dict(id=rid,path=path,range_printed=p,range_pdf=q,content_class=cls,
                     commit=FakeGit.old,blob=blob(prior),gate='verified',contiguous_advance=False)
        before = dict(id=SOURCE,catalog_number='FanPro10664',publisher='FanPro',edition='SR3',source_pdf_sha256=PDF_SHA,
                      postscan_verified_mechanics_recovery=dict(source_pdf_sha256=PDF_SHA,verified_semantic_records=[entry]))
        after=copy.deepcopy(before)
        pointer='/postscan_verified_mechanics_recovery/verified_semantic_records/0'
        ptr(after,pointer).update(commit=FakeGit.semantic,blob=blob(candidate))
        g=FakeGit(path,prior,candidate,raw(before),raw(after))
        c=dict(protocol='sr3-gate/v1',status='verified',source=SOURCE,pdf_sha256=PDF_SHA,path=path,record_id=rid,
               printed_pages=pstr,pdf_pages=qstr,commit_sha=g.semantic,expected_blob_sha=blob(candidate),
               readback_blob_sha=blob(candidate),candidate_sha256=digest(candidate),immutable_sha256='e'*64)
        t=dict(status='new_or_changed_verified_registration',index_parent=g.semantic,index_commit=g.index,index_pointer=pointer,prior_same_record_registrations=1)
        if flat:
            r=dict(semantic_commit=g.semantic,semantic_blob=blob(candidate),semantic_bytes=len(candidate),
                   semantic_exact_commit_and_main_readback=True,index_commit=g.index,index_blob=blob(raw(after)),
                   index_bytes=len(raw(after)),index_exact_commit_and_main_readback=True,index_commit_changed_paths=[MANIFEST],global_pages_advanced=0)
        else:
            flag='exact_pinned_commit_and_live_main_utf8_git_sha1'
            r=dict(semantic=dict(commit=g.semantic,blob=blob(candidate),bytes=len(candidate),**{flag:True}),
                   index=dict(commit=g.index,blob=blob(raw(after)),bytes=len(raw(after)),**{flag:True,'only_manifest_registration_commit_and_blob_changed':True}),
                   source=SOURCE,global_pages_advanced=0,formal_acceptance=False)
        return g,r,c,t

    def check(self,g,r,c,t):
        e=dict(index_commit=g.index,confirm=c,historical_index_receipt_artifact=artifact(raw(r)),
               historical_index_snapshot_artifact=artifact(g.read(MANIFEST,g.index)))
        return verify(g,MANIFEST,e,t)

    def test_original_shapes(self):
        for path,flat in ((PROTECTIVE,False),(PSYCHOMETRY,False),(PSYCHOMETRY,True)):
            out=self.check(*self.fixture(path,flat))
            self.assertEqual(out['status'],'consistent_original_index_artifacts')
            self.assertFalse(out['formal_acceptance'])
            self.assertFalse(out['predecessor_original_custody_verified'])

    def test_receipt_flags_counts_identity(self):
        for key,val in [('semantic_bytes',True),('index_bytes',0),('global_pages_advanced',False),
                        ('semantic_blob','0'*40),('index_blob','0'*40),('index_exact_commit_and_main_readback',1),
                        ('index_commit_changed_paths',[MANIFEST,'other'])]:
            g,r,c,t=self.fixture(PSYCHOMETRY,True);r[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError): self.check(g,r,c,t)

    def test_confirm_scope(self):
        for key,val in [('source','other'),('pdf_pages','29-30'),('printed_pages','30-31'),('pdf_sha256','0'*64),('candidate_sha256','0'*64)]:
            g,r,c,t=self.fixture();c[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError): self.check(g,r,c,t)

    def test_nested_flags(self):
        g,r,c,t=self.fixture();r['index']['only_manifest_registration_commit_and_blob_changed']=1
        with self.assertRaises(ValueError):self.check(g,r,c,t)
        g,r,c,t=self.fixture();r['formal_acceptance']=True
        with self.assertRaises(ValueError):self.check(g,r,c,t)

    def test_manifest_changes(self):
        for which in ('edition','duplicate','other'):
            g,r,c,t=self.fixture(PSYCHOMETRY,True);a=parse(g.read(MANIFEST,g.index))
            if which=='edition':a['edition']='SR2'
            elif which=='duplicate':a['postscan_verified_mechanics_recovery']['verified_semantic_records'].append(copy.deepcopy(ptr(a,t['index_pointer'])))
            else:a['unrelated']=True
            g.data[MANIFEST,g.index]=raw(a);r.update(index_blob=blob(raw(a)),index_bytes=len(raw(a)))
            with self.subTest(which=which),self.assertRaises(ValueError):self.check(g,r,c,t)

    def test_predecessor_bytes(self):
        g,r,c,t=self.fixture();g.data[g.path,g.parent]=b'unrelated'
        with self.assertRaises(ValueError):self.check(g,r,c,t)

    def test_parent_and_transition(self):
        g,r,c,t=self.fixture();t['prior_same_record_registrations']=True
        with self.assertRaises(ValueError):self.check(g,r,c,t)
        g,r,c,t=self.fixture();g.parents[g.index]=g.parent
        with self.assertRaises(ValueError):self.check(g,r,c,t)


if __name__ == '__main__':
    unittest.main()
