"""Synthetic positive/adversarial tests; actual originals are tested separately."""
import base64
import copy
import io
import json
import unittest
import zipfile
from inline_index_receipt import blob, digest
from sota64_correction_receipts import verify, SCOPES, ORZET, PRISON, MOTION, SNITCH, DECEMBER_SCOPES, MANIFEST, SOURCE, PDF_SHA, folios


def enc(x):
    return json.dumps(x, sort_keys=True).encode()


def art(b):
    return {'bytes_base64':base64.b64encode(b).decode(),'sha256':digest(b),'original_locator':'synthetic fixture'}


class History:
    def __init__(self, files): self.files = files
    def read(self, path, ref=None): return self.files[(path,ref)]
    def ancestor(self, old, new):
        if (old,new)!=('a'*40,'b'*40): raise ValueError('wrong ancestry')


def fixture(path, extra_candidate=False, wrong_input_manifest=False):
    rid, printed, pdf, cls, note_key, prefix, prior_name, pc, pb, field = SCOPES[path]
    prior, candidate, baseline = b'prior bytes', b'candidate bytes', b'baseline bytes'
    if path in DECEMBER_SCOPES:
        def data(value):
            d = value
            for segment in reversed(field.strip('/').split('/')): d = {segment:d}
            return enc(d)
        prior, candidate = data('previous'), data('corrected')
        if extra_candidate: candidate = enc(dict(json.loads(candidate), unrelated='not a source correction'))
    sc, index, parent = 'b'*40,'c'*40,'b'*40 if path in (ORZET,MOTION,SNITCH) else 'd'*40
    sb = blob(candidate)
    plan = dict(protocol='sr3-gate/v1', status='preflighted', source=SOURCE, pdf_sha256=PDF_SHA,
                path=path, record_id=rid, printed_pages=folios(printed), pdf_pages=folios(pdf),
                candidate_sha256=digest(candidate), immutable_sha256='e'*64, expected_blob_sha=sb)
    confirm=dict(plan,status='verified',commit_sha=sc,readback_blob_sha=sb)
    journal={'baseline':baseline,'candidate':candidate,'plan':enc(plan)}
    entry=dict(id=rid,path=path,range_printed=printed,range_pdf=pdf,content_class=cls,commit=sc,blob=sb,gate='verified',contiguous_advance=False)
    old=dict(entry,commit='a'*40,blob=blob(prior))
    before=dict(id=SOURCE,source_pdf_sha256=PDF_SHA,catalog_number='FanPro25004',publisher='FanPro',edition='SR3',physical_pdf_pages=170,verified_semantic_records=[old])
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for k,f in [('baseline','baseline.yml'),('candidate','candidate.yml'),('plan','plan.json')]: z.writestr(prefix+f,journal[k])
        z.writestr(prior_name,prior)
        if path in DECEMBER_SCOPES:
            z.writestr(prefix+'input-manifest.yml',enc(dict(before, unrelated=True)) if wrong_input_manifest else enc(before))
            z.writestr(prefix+'source-review.txt',b'synthetic source review')
    archive=out.getvalue()
    note=dict(source_pdf_sha256=PDF_SHA,exact_verified_input_manifest_blob=blob(enc(before)),record=rid,original_printed=printed,physical_pdf=pdf,semantic_commit=sc,semantic_blob=sb,candidate_sha256=digest(candidate),immutable_sha256='e'*64,confirmation='verified',corrected_fields=[field],new_global_contiguous_pages=0,**{pc:old['commit'],pb:old['blob']})
    if path==ORZET: note['prewrite_archive_sha256']=digest(archive)
    if path in DECEMBER_SCOPES:
        cp, cf = DECEMBER_SCOPES[path]
        note.update(original_printed=cp,physical_pdf=cf,source=SOURCE,actual_source_verification='source_pdf_hash_verified',
                    baseline_sha256=digest(baseline),prewrite_archive_sha256=digest(archive),newly_confirmed_mechanical_fields=1)
    after=dict(before,verified_semantic_records=[entry],**{note_key:note}); snap=enc(after)
    if path==ORZET:
        r=dict(commit=index,blob=blob(snap),bytes=len(snap),sha256=digest(snap),readback='live connector blob and local exact index match; separate raw full connector readback not archived',semantic_commit=sc,semantic_blob=sb)
    elif path in DECEMBER_SCOPES:
        r=dict(semantic_commit=sc,semantic_blob=sb,semantic_bytes=len(candidate),semantic_commit_and_main_exact_blob_recomputed=True,
               index_commit=index,index_blob=blob(snap),index_bytes=len(snap),index_commit_and_main_exact_blob_recomputed=True,
               unrelated_registrations_preserved=0,prewrite_archive_sha256=digest(archive),global_page_credit=0)
    else:
        r=dict(semantic_commit=sc,semantic_blob=sb,semantic_readback='matching live and pinned commit blob and connector text; expected staged blob matches',index_commit=index,index_blob=blob(snap),index_readback='matching pinned and current manifest blob and connector text; matches local generated index bytes',prewrite_archive_sha256=digest(archive),new_mechanical_fields=0,corrected_campaign_guidance_fields=1,indexed_records=1,global_page_credit=0,independent_book_acceptance=False)
    tx=dict(confirm=confirm,index_commit=index,prewrite_journal_artifact={k:art(v) for k,v in journal.items()},historical_prewrite_zip_artifact=art(archive))
    tr=dict(index_commit=index,index_parent=parent,index_pointer='/verified_semantic_records/0',prior_same_record_registrations=1,status='new_or_changed_verified_registration')
    g=History({(MANIFEST,index):snap,(MANIFEST,parent):enc(before),(path,'a'*40):prior,(path,sc):candidate,(path,None):candidate})
    return g,r,after,tx,tr


class CorrectionTests(unittest.TestCase):
    def check(self, c, repin=False):
        g,r,doc,tx,tr=c; raw=enc(doc)
        if repin:
            g.files[(MANIFEST,tr['index_commit'])]=raw
            if 'bytes' in r: r.update(blob=blob(raw),bytes=len(raw),sha256=digest(raw))
            else:
                r['index_blob']=blob(raw)
                if 'index_bytes' in r: r['index_bytes']=len(raw)
        def ptr(x,p):
            for part in p.strip('/').split('/'): x=x[int(part)] if isinstance(x,list) else x[part]
            return x
        return verify(g,r,enc(r),raw,tx,tr,json.loads,ptr)

    def test_both_formats_and_custody_boundary(self):
        for p in SCOPES:
            result=self.check(fixture(p))
            self.assertFalse(result['formal_acceptance'])
            self.assertFalse(result['predecessor_original_receipt_verified'])
            self.assertFalse(result['independent_custody_attested_by_adapter'])

    def test_december_exact_receipt_shape_and_sizes(self):
        for path in DECEMBER_SCOPES:
            for key,value,reason in [('semantic_bytes',True,'sizes_or_credit'),('index_bytes',0,'sizes_or_credit'),
                    ('global_page_credit',False,'sizes_or_credit'),('unrelated_registrations_preserved',1,'note_or_count'),
                    ('semantic_commit_and_main_exact_blob_recomputed',1,'shape_or_claim'),
                    ('index_commit_and_main_exact_blob_recomputed',False,'shape_or_claim')]:
                c=fixture(path); c[1][key]=value
                with self.assertRaisesRegex(ValueError,reason): self.check(c)

    def test_december_correction_folio_is_not_record_range(self):
        c=fixture(MOTION); c[2][SCOPES[MOTION][4]]['original_printed']=[64,68]
        with self.assertRaisesRegex(ValueError,'manifest_note'): self.check(c,True)

    def test_december_baseline_and_original_input_pins(self):
        for path in DECEMBER_SCOPES:
            c=fixture(path); c[2][SCOPES[path][4]]['baseline_sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'original_inputs'): self.check(c,True)
            c=fixture(path); c[2][SCOPES[path][4]]['prewrite_archive_sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'note_or_count'): self.check(c,True)

    def test_december_extra_rule_or_wrong_original_input_fails(self):
        for path in DECEMBER_SCOPES:
            with self.assertRaisesRegex(ValueError,'unrelated_record_change'): self.check(fixture(path,extra_candidate=True))
            with self.assertRaisesRegex(ValueError,'original_inputs'): self.check(fixture(path,wrong_input_manifest=True))

    def test_wrong_source_and_folio(self):
        for key,val in [('pdf_sha256','0'*64),('printed_pages','1'),('source','other')]:
            c=fixture(ORZET);c[3]['confirm'][key]=val
            with self.assertRaisesRegex(ValueError,'confirm_scope'): self.check(c)

    def test_exact_original_claims(self):
        c=fixture(ORZET);c[1]['readback']='raw connector capture archived'
        with self.assertRaisesRegex(ValueError,'shape_or_claim'): self.check(c)
        c=fixture(PRISON);c[1]['semantic_readback']='unverified'
        with self.assertRaisesRegex(ValueError,'shape_or_claim'): self.check(c)

    def test_bool_not_integer_or_formal_acceptance(self):
        for k,v in [('new_mechanical_fields',False),('indexed_records',True),('global_page_credit',1),('independent_book_acceptance',True)]:
            c=fixture(PRISON);c[1][k]=v
            with self.assertRaisesRegex(ValueError,'counts_or_acceptance'): self.check(c)

    def test_snapshot_receipt_and_history_pins(self):
        c=fixture(ORZET);c[1]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'snapshot_digest'): self.check(c)
        c=fixture(PRISON);c[1]['index_blob']='0'*40
        with self.assertRaisesRegex(ValueError,'actual_transition'): self.check(c)

    def test_actual_predecessor_transition_required(self):
        c=fixture(ORZET);c[4]['prior_same_record_registrations']=0
        with self.assertRaisesRegex(ValueError,'actual_transition'): self.check(c)
        c=fixture(ORZET);c[4]['index_parent']='d'*40
        with self.assertRaisesRegex(ValueError,'index_parent'): self.check(c)

    def test_manifest_duplicate_and_unrelated_changes(self):
        c=fixture(ORZET);c[2]['verified_semantic_records'].append(copy.deepcopy(c[2]['verified_semantic_records'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate_registration'): self.check(c,True)
        c=fixture(PRISON);c[2]['unrelated']='not allowed'
        with self.assertRaisesRegex(ValueError,'unrelated_change'): self.check(c,True)

    def test_manifest_note_pin_and_zero_credit(self):
        for path in SCOPES:
            c=fixture(path);c[2][SCOPES[path][4]]['new_global_contiguous_pages']=False
            with self.assertRaisesRegex(ValueError,'manifest_note'): self.check(c,True)

    def test_archive_digest_or_predecessor_bytes(self):
        c=fixture(ORZET);c[3]['historical_prewrite_zip_artifact']=art(b'wrong')
        with self.assertRaisesRegex(ValueError,'prewrite_zip_digest'): self.check(c)
        c=fixture(PRISON);c[0].files[(PRISON,'a'*40)]=b'wrong'
        with self.assertRaisesRegex(ValueError,'predecessor_bytes'): self.check(c)

    def test_original_journal_or_current_bytes(self):
        c=fixture(PRISON);c[3]['prewrite_journal_artifact']['baseline']=art(b'wrong')
        with self.assertRaisesRegex(ValueError,'prewrite_zip_members'): self.check(c)
        c=fixture(ORZET);c[0].files[(ORZET,None)]=b'wrong'
        with self.assertRaisesRegex(ValueError,'candidate_bytes'): self.check(c)


if __name__=='__main__':
    unittest.main()
