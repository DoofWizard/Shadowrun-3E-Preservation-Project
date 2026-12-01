import io,os,zipfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from mits_spirit_staged_receipt import check_archives,archive,PRE,POST,sha,SCOPES,verify_history,IDENTITY
from validator import Git
D=Path(os.environ.get('SR3_MITS_ARCHIVE_DIR','.')); R=Path(os.environ.get('SR3_MITS_HISTORY_REPO','.')); head=os.environ.get('SR3_MITS_HISTORY_HEAD','')
P='entities/spirits/watcher.yml'
def fixture(name): return (D/name).read_bytes()
pre=fixture('MitS-watcher-entity-20261201-prewrite.zip') if head else b''
post=fixture('MitS-watcher-entity-20261201-confirmed.zip') if head else b''
def mutate(raw,name,fn):
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            data=src.read(n)
            if n==name: data=fn(data)
            if data is not None: dst.writestr(n,data)
    return out.getvalue()
def jsonedit(k,v):
    def edit(raw):
        a=json.loads(raw); a[k]=v; return json.dumps(a).encode()
    return edit
@unittest.skipUnless(head, "requires authorized local original journals and full history")
class ActualArchives(unittest.TestCase):
    def rejects(self,a,b,code):
        with self.assertRaisesRegex(ValueError,code): check_archives(a,b,sha(a),sha(b),P)
    def test_all_three_original_pairs(self):
        for path in SCOPES:
            name=Path(path).stem
            a=(D/f'MitS-{name}-entity-20261201-prewrite.zip').read_bytes(); b=(D/f'MitS-{name}-entity-20261201-confirmed.zip').read_bytes()
            d=verify_history(Git(R,head),IDENTITY,path,a,b,sha(a),sha(b))
            self.assertEqual(d['status'],'BLOCKED'); self.assertFalse(d['formal_acceptance']); self.assertTrue(d['present_day_confirm_rechecked'])
    def test_wrong_digest(self):
        with self.assertRaisesRegex(ValueError,'archive_pin'): archive(pre,'0'*64,PRE)
    def test_missing_member(self): self.rejects(mutate(pre,'review.json',lambda _:None),post,'members_mismatch')
    def test_changed_common_member(self): self.rejects(pre,mutate(post,'review.json',lambda x:x+b' '),'prewrite_changed')
    def test_duplicate_baseline(self):
        fn=lambda x:x+b' '
        self.rejects(mutate(pre,'baseline.yml',fn),mutate(post,'baseline.yml',fn),'duplicate_member_mismatch')
    def test_wrong_confirm(self): self.rejects(pre,mutate(post,'confirm.json',jsonedit('readback_blob_sha','a'*40)),'confirm_mismatch')
    def test_wrong_stage(self):
        fn=jsonedit('baseline_sha256','0'*64); self.rejects(mutate(pre,'stage.json',fn),mutate(post,'stage.json',fn),'stage_mismatch')
    def test_wrong_preflight(self):
        fn=jsonedit('immutable_sha256','0'*64); self.rejects(mutate(pre,'preflight.json',fn),mutate(post,'preflight.json',fn),'preflight_mismatch')
    def test_wrong_page_scope(self):
        fn=jsonedit('reviewed_pdf_pages',[99]); self.rejects(mutate(pre,'review.json',fn),mutate(post,'review.json',fn),'review_scope')
    def test_wrong_source_receipt(self): self.rejects(pre,mutate(post,'source-verify-after.json',jsonedit('sha256','0'*64)),'source_verify_receipt')
    def test_index_integer_not_boolean(self): self.rejects(pre,mutate(post,'index.json',jsonedit('exact_semantic_readback',1)),'index_receipt_mismatch')
    def test_index_credit_tampered(self):
        self.rejects(pre,mutate(post,'index-addition.yml',lambda x:x.replace(b'global_page_credit: 0',b'global_page_credit: 1')),'registration_mismatch')
    def test_wrong_edition(self):
        with self.assertRaisesRegex(ValueError,'scope_mismatch'): verify_history(None,dict(IDENTITY,edition='SR2'),P,pre,post,sha(pre),sha(post))
class SyntheticArchiveSafety(unittest.TestCase):
    def test_safe_archive(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z: z.writestr('member',b'value')
        raw=buf.getvalue()
        self.assertEqual(archive(raw,sha(raw),{'member'}),{'member':b'value'})
    def test_wrong_hash(self):
        with self.assertRaisesRegex(ValueError,'archive_pin'): archive(b'bytes','0'*64,set())
    def test_extra_member(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z: z.writestr('extra',b'value')
        raw=buf.getvalue()
        with self.assertRaisesRegex(ValueError,'members_mismatch'): archive(raw,sha(raw),set())
    def test_unsafe_name(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z: z.writestr('../escape',b'value')
        raw=buf.getvalue()
        with self.assertRaisesRegex(ValueError,'unsafe_member'): archive(raw,sha(raw),{'../escape'})
    def test_wrong_scope(self):
        with self.assertRaisesRegex(ValueError,'scope_mismatch'): verify_history(None,dict(IDENTITY,edition='SR2'),P,b'',b'','','')

if __name__=='__main__': unittest.main(verbosity=2)
