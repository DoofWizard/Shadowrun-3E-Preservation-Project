"""Synthetic adversarial fixtures for the narrow recent receipt adapter."""
import copy
import io
import json
import unittest
import zipfile
from r3r_recent_index_receipts import (adapt, blob, sha, MANIFEST, SOURCE, SOURCE_SHA,
                                       RECORDS, GRIDLINK, COMPACT, INTERMEDIATE, LATEST, REGS, folios, verify_artifact_bundle)


def encode(obj):
    return json.dumps(obj, sort_keys=True).encode()


def make_zip(journal, duplicate=False):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for k, f in [('baseline', 'baseline.yml'), ('candidate', 'candidate.yml'), ('plan', 'plan.json')]:
            z.writestr('journal/' + f, journal[k])
        if duplicate:
            z.writestr('journal/plan.json', journal['plan'])
    return out.getvalue()


def fixture(shape, record_path=None):
    path, (_, rid, printed, pdf, cls) = next((p, v) for p, v in RECORDS.items()
                                               if v[0] == shape and (record_path is None or p == record_path))
    journal = {'baseline': b'synthetic baseline', 'candidate': b'synthetic candidate'}
    sc, sb = 'a'*40, blob(journal['candidate'])
    plan = dict(protocol='sr3-gate/v1', status='preflighted', source=SOURCE, pdf_sha256=SOURCE_SHA,
                path=path, record_id=rid, printed_pages=folios(printed), pdf_pages=folios(pdf),
                candidate_sha256=sha(journal['candidate']), expected_blob_sha=sb, immutable_sha256='c'*64)
    journal['plan'] = encode(plan)
    confirm = dict(plan, status='verified', commit_sha=sc, readback_blob_sha=sb)
    before = dict(id=SOURCE, source_pdf_sha256=SOURCE_SHA, catalog_number='FanPro10662',
                  edition='Shadowrun Third Edition', publisher='FanPro', verified_semantic_records=[])
    entry = dict(id=rid, path=path, range_printed=list(printed), range_pdf=list(pdf), content_class=cls,
                 commit=sc, blob=sb, baseline_sha256=sha(journal['baseline']), candidate_sha256=plan['candidate_sha256'],
                 immutable_sha256=plan['immutable_sha256'], original_source_sha256=SOURCE_SHA,
                 gate='verified', contiguous_advance=False)
    after = dict(before, verified_semantic_records=[entry])
    parent = blob(encode(before)); archive = make_zip(journal)
    receipt = dict(index_commit='b'*40, index_blob=blob(encode(after)))
    if shape == GRIDLINK:
        receipt.update(previous_manifest_blob=parent, historical_exact=True, live_exact=True, registrations=1)
    elif shape == COMPACT:
        receipt = dict(commit_sha=receipt['index_commit'], blob_sha=receipt['index_blob'],
                       previous_manifest_blob=parent, exact_commit_and_live_readback=True,
                       verified_semantic_records=1)
    elif shape == INTERMEDIATE:
        receipt.update(semantic_commit=sc, semantic_blob=sb, prior_blob=parent, exact_historical_readback=True,
                       exact_live_readback=True, registered_before=0, registered_after=1)
    else:
        receipt.update(semantic_commit=sc, semantic_blob=sb, semantic_exact_historical_and_live_readback=True,
                       manifest_before=parent, index_exact_historical_and_live_readback=True,
                       registrations_before=0, registrations_after=1, global_page_credit=0,
                       prewrite_archive_sha256=sha(archive))
    return receipt, before, after, confirm, journal, archive


class TestRecentReceipt(unittest.TestCase):
    def check(self, case, *, repin=False):
        r, before, after, confirm, journal, archive = case
        if repin:
            r['blob_sha' if 'blob_sha' in r else 'index_blob'] = blob(encode(after))
        return adapt(r, encode(after), MANIFEST, confirm, blob(encode(before)),
                     parent_snapshot=encode(before), journal=journal, parse=json.loads, prewrite_zip=archive)

    def test_four_formats(self):
        for shape in (GRIDLINK, COMPACT, INTERMEDIATE, LATEST):
            with self.subTest(shape=shape):
                self.assertEqual(self.check(fixture(shape))[0], 'b'*40)

    def test_all_scoped_record_identities(self):
        for path, (shape, *_) in RECORDS.items():
            with self.subTest(path=path):
                self.assertEqual(self.check(fixture(shape, path))[0], 'b'*40)

    def test_p25_character_option_and_task_pool_exact_scope(self):
        for path, cls in (
            ('options/vehicles/r3-revised-robot-drone-phobia-condition-p25.yml', 'character_option'),
            ('rules/vehicles/r3-revised-rigging-task-pool-qualifications-p25.yml', 'rule_exact'),
        ):
            with self.subTest(path=path):
                self.assertEqual(self.check(fixture(GRIDLINK, path))[0], 'b'*40)
                c = fixture(GRIDLINK, path); c[2][REGS][0]['content_class'] = 'equipment_stat'
                with self.assertRaisesRegex(ValueError, 'registration_identity'): self.check(c, repin=True)
                c = fixture(GRIDLINK, path); c[3]['pdf_pages'] = '28'
                with self.assertRaisesRegex(ValueError, 'record_scope'): self.check(c)
                c = fixture(GRIDLINK, path); c[0]['live_exact'] = False
                with self.assertRaisesRegex(ValueError, 'readback_flags'): self.check(c)
                c = fixture(COMPACT); c[3]['path'] = path
                with self.assertRaisesRegex(ValueError, 'record_receipt_shape'): self.check(c)

    def test_wrong_source(self):
        c = fixture(LATEST); c[3]['source'] = 'source.other'
        with self.assertRaisesRegex(ValueError, 'verified_source_confirm'): self.check(c)

    def test_wrong_page(self):
        c = fixture(LATEST); c[3]['pdf_pages'] = '1'
        with self.assertRaisesRegex(ValueError, 'record_scope'): self.check(c)

    def test_wrong_record(self):
        c = fixture(GRIDLINK); c[3]['path'] = 'rules/unknown.yml'
        with self.assertRaisesRegex(ValueError, 'record_path'): self.check(c)

    def test_wrong_class(self):
        c = fixture(LATEST); c[2][REGS][0]['content_class'] = 'equipment_stat'
        with self.assertRaisesRegex(ValueError, 'registration_identity'): self.check(c, repin=True)

    def test_wrong_parent(self):
        c = fixture(LATEST); c[0]['manifest_before'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'parent_snapshot_pin'): self.check(c)

    def test_wrong_snapshot(self):
        c = fixture(LATEST); c[0]['index_blob'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'snapshot_pin'): self.check(c)

    def test_false_readback(self):
        c = fixture(INTERMEDIATE); c[0]['exact_live_readback'] = False
        with self.assertRaisesRegex(ValueError, 'readback_flags'): self.check(c)

    def test_bool_count(self):
        c = fixture(GRIDLINK); c[0]['registrations'] = True
        with self.assertRaisesRegex(ValueError, 'registration_count'): self.check(c)

    def test_compact_readback_must_be_boolean_true(self):
        c = fixture(COMPACT); c[0]['exact_commit_and_live_readback'] = 1
        with self.assertRaisesRegex(ValueError, 'readback_flags'): self.check(c)

    def test_compact_count_must_be_integer(self):
        c = fixture(COMPACT); c[0]['verified_semantic_records'] = True
        with self.assertRaisesRegex(ValueError, 'registration_count'): self.check(c)

    def test_compact_wrong_parent(self):
        c = fixture(COMPACT); c[0]['previous_manifest_blob'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'parent_snapshot_pin'): self.check(c)

    def test_compact_wrong_snapshot(self):
        c = fixture(COMPACT); c[0]['blob_sha'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'snapshot_pin'): self.check(c)

    def test_compact_wrong_schema_for_record(self):
        c = fixture(COMPACT); c[3]['path'] = 'rules/vehicles/r3-revised-gridlink-operation-p16.yml'
        with self.assertRaisesRegex(ValueError, 'record_receipt_shape'): self.check(c)

    def test_compact_unrelated_change(self):
        c = fixture(COMPACT); c[2]['unrelated'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'unrelated_manifest_change'): self.check(c, repin=True)

    def test_bool_credit(self):
        c = fixture(LATEST); c[0]['global_page_credit'] = False
        with self.assertRaisesRegex(ValueError, 'global_page_credit'): self.check(c)

    def test_nonappend(self):
        c = fixture(LATEST); c[2][REGS].clear()
        with self.assertRaisesRegex(ValueError, 'non_append'): self.check(c, repin=True)

    def test_other_manifest_change(self):
        c = fixture(LATEST); c[2]['unrelated'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'unrelated_manifest_change'): self.check(c, repin=True)

    def test_extra_receipt_field(self):
        c = fixture(LATEST); c[0]['unrecognized'] = True
        with self.assertRaisesRegex(ValueError, 'receipt_schema'): self.check(c)

    def test_duplicate_registration(self):
        r, before, after, confirm, journal, archive = fixture(LATEST)
        before[REGS] = copy.deepcopy(after[REGS]); after[REGS].insert(0, copy.deepcopy(after[REGS][0]))
        r.update(manifest_before=blob(encode(before)), registrations_before=1, registrations_after=2)
        with self.assertRaisesRegex(ValueError, 'duplicate_registration'):
            self.check((r,before,after,confirm,journal,archive), repin=True)

    def test_plan_conflict(self):
        c = fixture(INTERMEDIATE); plan=json.loads(c[4]['plan']); plan['status']='pending'; c[4]['plan']=encode(plan)
        with self.assertRaisesRegex(ValueError, 'plan_confirm_identity'): self.check(c)

    def test_bad_candidate(self):
        c = fixture(LATEST); c[4]['candidate']=b'wrong'
        with self.assertRaisesRegex(ValueError, 'candidate_bytes'): self.check(c)

    def test_bad_baseline(self):
        c = fixture(LATEST); c[4]['baseline']=b'wrong'
        with self.assertRaisesRegex(ValueError, 'registration_identity'): self.check(c, repin=True)

    def test_missing_original_zip(self):
        c = list(fixture(LATEST)); c[5] = None
        with self.assertRaisesRegex(ValueError, 'original_prewrite_zip_required'): self.check(c)

    def test_changed_original_zip(self):
        c = list(fixture(LATEST)); c[5] += b'changed'
        with self.assertRaisesRegex(ValueError, 'prewrite_zip_digest_mismatch'): self.check(c)

    def test_zip_journal_mismatch(self):
        c = list(fixture(LATEST)); wrong=dict(c[4], candidate=b'wrong'); c[5]=make_zip(wrong)
        c[0]['prewrite_archive_sha256']=sha(c[5])
        with self.assertRaisesRegex(ValueError, 'prewrite_zip_journal_mismatch'): self.check(c)

    def test_typed_registration(self):
        c=fixture(LATEST); c[2][REGS][0]['contiguous_advance']=0
        with self.assertRaisesRegex(ValueError, 'registration_identity'): self.check(c, repin=True)


    def bundle(self, shape, *, change=None):
        receipt, before, after, confirm, journal, archive = fixture(shape)
        index_commit = receipt['commit_sha'] if shape == COMPACT else receipt['index_commit']
        transaction = {'index_commit': index_commit, 'confirm': confirm,
                       'prewrite_journal_artifact': journal, 'historical_prewrite_zip_artifact': archive}
        transition = {'status': 'new_or_changed_verified_registration', 'index_commit': index_commit,
                      'index_pointer': '/verified_semantic_records/0'}
        if change == 'pointer': transition['index_pointer'] = '/verified_semantic_records/1'
        if change == 'transition': transition['status'] = 'unverified'
        if change == 'archive': del transaction['historical_prewrite_zip_artifact']
        return verify_artifact_bundle(receipt, encode(receipt), encode(after), MANIFEST, transaction,
                                      transition, encode(before), parse=json.loads, artifact=lambda x:x)

    def test_bundle_formats(self):
        for shape in (GRIDLINK, COMPACT, INTERMEDIATE, LATEST):
            with self.subTest(shape=shape):
                result = self.bundle(shape)
                self.assertTrue(result['receipt_prior_blob_checked'])
                self.assertFalse(result['formal_acceptance'])

    def test_bundle_pointer(self):
        with self.assertRaisesRegex(ValueError, 'actual_index_pointer'): self.bundle(LATEST, change='pointer')

    def test_bundle_transition(self):
        with self.assertRaisesRegex(ValueError, 'actual_transition_required'): self.bundle(LATEST, change='transition')

    def test_bundle_original_archive(self):
        with self.assertRaisesRegex(ValueError, 'original_prewrite_zip_required'): self.bundle(LATEST, change='archive')


if __name__ == '__main__': unittest.main()
