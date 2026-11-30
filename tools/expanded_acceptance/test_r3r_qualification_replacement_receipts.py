"""Synthetic and adversarial checks; never source or custody evidence."""
import copy
import io
import json
import unittest
import zipfile

import r3r_qualification_replacement_receipts as r


def raw(obj):
    return json.dumps(obj, sort_keys=True).encode()


def pack(members):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for name, value in members.items():
            z.writestr(name, value)
    return stream.getvalue()


class QualificationTests(unittest.TestCase):
    def fixture(self, path):
        key, printed, pdf = r.SPECS[path]
        identity = dict(id='fixture', path=path, range_printed=[printed, printed],
                        range_pdf=[pdf, pdf], content_class='equipment_stat',
                        original_source_sha256=r.SOURCE_SHA, gate='verified', contiguous_advance=False)
        prior, baseline, candidate = b'old', b'baseline', b'corrected'
        old = {**identity, 'commit':'1'*40, 'blob':r.blob(prior),
               'baseline_sha256':'2'*64, 'candidate_sha256':r.sha(prior), 'immutable_sha256':'3'*64}
        new = {**identity, 'commit':'4'*40, 'blob':r.blob(candidate),
               'baseline_sha256':r.sha(baseline),'candidate_sha256':r.sha(candidate),'immutable_sha256':'5'*64}
        source = dict(id=r.SOURCE, source_pdf_sha256=r.SOURCE_SHA, catalog_number='FanPro10662', edition='Shadowrun Third Edition', publisher='FanPro', pending_normalization=[])
        before = {**source, r.REGS:[old, {'id':'other','path':'other'}]}
        plan = dict(protocol='sr3-gate/v1', status='preflighted', source=r.SOURCE, pdf_sha256=r.SOURCE_SHA,
                    printed_pages=str(printed), pdf_pages=str(pdf), record_id='fixture', path=path,
                    candidate_sha256=r.sha(candidate), expected_blob_sha=r.blob(candidate), immutable_sha256='5'*64)
        pre = {'prior.yml':prior, 'review.json':b'{}','journal/baseline.yml':baseline,'journal/candidate.yml':candidate,'journal/plan.json':raw(plan)}
        pre_raw = pack(pre)
        after = {**source, r.REGS:[new, before[r.REGS][1]], key:dict(prior_verified_registration=old,
                 current_commit='4'*40,current_blob=r.blob(candidate),source_verification_manifest_blob=r.blob(raw(before)),
                 source_pdf_verification='source_pdf_hash_verified',prewrite_archive_sha256=r.sha(pre_raw),
                 gate='verified',new_record_count=0,global_page_credit=0,acceptance='coverage_only')}
        receipt = dict(semantic_commit='4'*40,semantic_blob=r.blob(candidate),index_commit='6'*40,
                       manifest_blob=r.blob(raw(after)),historical_and_live_exact_readback=True,registrations=2,pending=0,global_page_credit=0)
        post = {**pre,'candidate.yml':candidate,'baseline.yml':baseline,'indexed-manifest.yml':raw(after),
                'index-receipt.json':raw(receipt),'journal/confirm.json':raw({**plan,'status':'verified','commit_sha':'4'*40,'readback_blob_sha':r.blob(candidate)})}
        pins = dict(before_blob=r.blob(raw(before)),after_blob=r.blob(raw(after)),semantic_commit='4'*40,
                    semantic_blob=r.blob(candidate),index_commit='6'*40,prior_blob=r.blob(prior),index_parent='4'*40,
                    index_changed_paths=[r.MANIFEST],semantic_changed_paths=[path],pre_sha256=r.sha(pre_raw),post_sha256=r.sha(pack(post)))
        return pre_raw,post,before,after,receipt,pins

    def check(self, f):
        pre,post,before,after,receipt,pins=f
        post['indexed-manifest.yml']=raw(after)
        pins['after_blob']=r.blob(raw(after));receipt['manifest_blob']=pins['after_blob']
        post['index-receipt.json']=raw(receipt)
        post_raw=pack(post);pins['post_sha256']=r.sha(post_raw)
        return r.verify(pre,post_raw,raw(before),pins=pins,parse=json.loads)

    def test_both_paths(self):
        for path in r.SPECS:
            with self.subTest(path=path):
                result=self.check(self.fixture(path))
                self.assertFalse(result['formal_acceptance'])
                self.assertFalse(result['predecessor_custody_established'])

    def test_wrong_parent(self):
        f=self.fixture(next(iter(r.SPECS)));f[-1]['index_parent']='0'*40
        with self.assertRaisesRegex(ValueError,'index_transition'):self.check(f)

    def test_other_registration_changed(self):
        f=self.fixture(next(iter(r.SPECS)));f[3][r.REGS][1]={'id':'other','path':'wrong'}
        with self.assertRaisesRegex(ValueError,'unrelated_registration_change'):self.check(f)

    def test_predecessor_substitution(self):
        f=self.fixture(next(iter(r.SPECS)));f[3][next(k for k in f[3] if k.endswith('2026_11_30'))]['prior_verified_registration']={'id':'forged'}
        with self.assertRaisesRegex(ValueError,'history_section'):self.check(f)

    def test_false_zero(self):
        f=self.fixture(next(iter(r.SPECS)));f[4]['global_page_credit']=False
        with self.assertRaisesRegex(ValueError,'receipt_schema_or_pin'):self.check(f)

    def test_changed_confirmation(self):
        f=self.fixture(next(iter(r.SPECS)));f[1]['journal/confirm.json']=b'{}'
        with self.assertRaisesRegex(ValueError,'confirm_identity'):self.check(f)

    def test_mismatched_original_journal(self):
        f=self.fixture(next(iter(r.SPECS)));f[1]['journal/baseline.yml']=b'wrong'
        with self.assertRaisesRegex(ValueError,'archive_journal_mismatch'):self.check(f)


if __name__ == '__main__':
    unittest.main()
