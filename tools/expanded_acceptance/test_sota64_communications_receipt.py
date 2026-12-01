"""Synthetic tests; original archives are checked separately."""
import base64
import io
import json
import unittest
import zipfile
from inline_index_receipt import blob, digest, verify as dispatch
from sota64_communications_receipt import PATH, ID, NOTE, FIELD, MANIFEST, SOURCE, PDF_SHA


def enc(x):
    return json.dumps(x, sort_keys=True).encode()


def art(raw):
    return {'bytes_base64':base64.b64encode(raw).decode(),'sha256':digest(raw),'original_locator':'synthetic fixture'}


class History:
    def __init__(self, files): self.files=files
    def read(self, path, ref=None): return self.files[path,ref]
    def ancestor(self, old, new):
        if (old,new)!=('a'*40,'b'*40): raise ValueError('wrong ancestry')


class CommunicationReceiptTests(unittest.TestCase):
    def setUp(self):
        prior,candidate,baseline=b'prior',b'candidate',b'baseline'
        sc,ix='b'*40,'c'*40; sb=blob(candidate)
        plan=dict(protocol='sr3-gate/v1',status='preflighted',source=SOURCE,pdf_sha256=PDF_SHA,
                  path=PATH,record_id=ID,printed_pages='36-37',pdf_pages='37-38',
                  candidate_sha256=digest(candidate),immutable_sha256='e'*64,expected_blob_sha=sb)
        c=dict(plan,status='verified',commit_sha=sc,readback_blob_sha=sb)
        entry=dict(id=ID,path=PATH,range_printed=[36,37],range_pdf=[37,38],content_class='equipment_stat',
                   commit=sc,blob=sb,gate='verified',contiguous_advance=False)
        old=dict(entry,commit='a'*40,blob=blob(prior));before=dict(id=SOURCE,source_pdf_sha256=PDF_SHA,
            catalog_number='FanPro25004',publisher='FanPro',edition='SR3',physical_pdf_pages=170,
            verified_semantic_records=[old]);parent=enc(before)
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for n,v in {'prior-manifest.yml':parent,'prior-record.yml':prior,'baseline.yml':baseline,
                        'candidate.yml':candidate,'plan.json':enc(plan),'review.json':b'{}'}.items(): z.writestr(n,v)
        archive=out.getvalue()
        note=dict(source=SOURCE,source_pdf_sha256=PDF_SHA,exact_verified_input_manifest_blob=blob(parent),
                  actual_verify_source='source_pdf_hash_verified',printed=[36,37],pdf=[37,38],record=ID,
                  prior_commit=old['commit'],prior_blob=old['blob'],semantic_commit=sc,semantic_blob=sb,
                  candidate_sha256=plan['candidate_sha256'],immutable_sha256=plan['immutable_sha256'],
                  prewrite_archive_sha256=digest(archive),confirmation='verified',corrected_fields=[FIELD],
                  newly_confirmed_mechanical_fields=1,new_global_contiguous_pages=0)
        self.doc=dict(before,verified_semantic_records=[entry],**{NOTE:note});snap=enc(self.doc)
        self.receipt=dict(semantic_commit=sc,semantic_blob=sb,semantic_exact_readback=True,index_commit=ix,
                          manifest_blob=blob(snap),index_bytes=len(snap),historical_and_live_exact_readback=True)
        self.tx=dict(confirm=c,index_commit=ix,prewrite_journal_artifact={k:art(v) for k,v in
                     [('baseline',baseline),('candidate',candidate),('plan',enc(plan))]},
                     historical_prewrite_zip_artifact=art(archive),historical_index_receipt_artifact=art(enc(self.receipt)),
                     historical_index_snapshot_artifact=art(snap))
        self.transition=dict(status='new_or_changed_verified_registration',index_commit=ix,index_parent=sc,
                             index_pointer='/verified_semantic_records/0',prior_same_record_registrations=1)
        self.git=History({(MANIFEST,sc):parent,(MANIFEST,ix):snap,(PATH,old['commit']):prior,
                          (PATH,sc):candidate,(PATH,None):candidate})

    def check(self,repin=False):
        if repin:
            raw=enc(self.doc);self.git.files[MANIFEST,self.tx['index_commit']]=raw
            self.tx['historical_index_snapshot_artifact']=art(raw)
            self.receipt.update(manifest_blob=blob(raw),index_bytes=len(raw))
        self.tx['historical_index_receipt_artifact']=art(enc(self.receipt))
        return dispatch(self.git,MANIFEST,self.tx,self.transition)

    def test_positive_dispatch_and_limits(self):
        r=self.check();self.assertEqual(r['schema'],'sota64-communications-replacement-receipt/v1')
        self.assertIs(r['formal_acceptance'],False);self.assertIs(r['independent_custody_attested_by_adapter'],False)

    def test_readback_false_or_integer(self):
        for bad in (False,1,'true'):
            self.receipt['semantic_exact_readback']=bad
            with self.assertRaisesRegex(ValueError,'communications_readback'): self.check()

    def test_wrong_source(self):
        self.tx['confirm']['source']='other'
        with self.assertRaisesRegex(ValueError,'confirm_scope'): self.check()

    def test_wrong_length(self):
        self.receipt['index_bytes']+=1
        with self.assertRaisesRegex(ValueError,'communications_readback'): self.check()

    def test_unrelated_root_change(self):
        self.doc['other']='unexpected'
        with self.assertRaisesRegex(ValueError,'unrelated_change'): self.check(True)

    def test_duplicate_registration(self):
        self.doc['verified_semantic_records'].append(self.doc['verified_semantic_records'][0])
        with self.assertRaisesRegex(ValueError,'registration_inventory'): self.check(True)

    def test_no_page_credit(self):
        self.doc[NOTE]['new_global_contiguous_pages']=False
        with self.assertRaisesRegex(ValueError,'manifest_note'): self.check(True)

    def test_wrong_archive(self):
        self.tx['historical_prewrite_zip_artifact']=art(b'wrong')
        with self.assertRaisesRegex(ValueError,'prewrite_zip_digest'): self.check()

    def test_wrong_baseline(self):
        self.tx['prewrite_journal_artifact']['baseline']=art(b'wrong')
        with self.assertRaisesRegex(ValueError,'prewrite_zip_members'): self.check()

    def test_wrong_predecessor(self):
        self.git.files[PATH,'a'*40]=b'wrong'
        with self.assertRaisesRegex(ValueError,'predecessor_bytes'): self.check()

    def test_changed_current_record(self):
        self.git.files[PATH,None]=b'newer'
        with self.assertRaisesRegex(ValueError,'candidate_bytes'): self.check()

    def test_not_replacement(self):
        self.transition['prior_same_record_registrations']=0
        with self.assertRaisesRegex(ValueError,'actual_transition'): self.check()


if __name__=='__main__':
    unittest.main()
