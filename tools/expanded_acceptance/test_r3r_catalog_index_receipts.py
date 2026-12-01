"""Synthetic negative and positive fixtures for the two observed catalog layouts."""
import copy
import json
import unittest
from r3r_recent_index_receipts import (adapt, blob, sha, MANIFEST, SOURCE, SOURCE_SHA,
                                       CATALOG_ENTRY, CATALOG_AUTO, CATALOG_RECORDS, REGS,
                                       folios, verify_artifact_bundle)
from test_r3r_recent_index_receipts import encode, make_zip


def fixture(path):
    shape, rid, printed, pdf, cls = CATALOG_RECORDS[path]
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
    if shape == CATALOG_ENTRY:
        receipt = dict(index_commit='b'*40, manifest_blob=blob(encode(after)), prior_blob=parent,
                       historical_exact=True, live_exact=True, registration=copy.deepcopy(entry), global_page_credit=0)
    else:
        receipt = dict(index_commit='b'*40, index_blob=blob(encode(after)), semantic_commit=sc, semantic_blob=sb,
                       semantic_historical_live_base64_equal=True, index_direct_manifest_only_successor=True,
                       index_exact_historical_live_readback=True, local_index_snapshot_git_blob_verified=True,
                       prior_manifest_blob=parent, prewrite_archive_sha256=sha(archive),
                       prewrite_archive_byte_identical_readback=True, registration_count=1, global_pages_advanced=0)
    return [receipt, before, after, confirm, journal, archive]


ENTRY = next(p for p, v in CATALOG_RECORDS.items() if v[0] == CATALOG_ENTRY)
AUTO = next(p for p, v in CATALOG_RECORDS.items() if v[0] == CATALOG_AUTO)


class TestCatalogReceipt(unittest.TestCase):
    def check(self, case, repin=False):
        r, before, after, confirm, journal, archive = case
        if repin:
            r['manifest_blob' if 'manifest_blob' in r else 'index_blob'] = blob(encode(after))
        return adapt(r, encode(after), MANIFEST, confirm, blob(encode(before)),
                     parent_snapshot=encode(before), journal=journal, parse=json.loads, prewrite_zip=archive)

    def test_all_observed_paths(self):
        for path in CATALOG_RECORDS:
            with self.subTest(path=path):
                self.assertEqual(self.check(fixture(path))[0], 'b'*40)

    def test_reject_unknown_path_or_wrong_shape(self):
        c = fixture(ENTRY); c[3]['path'] = 'equipment/vehicles/unknown.yml'
        with self.assertRaisesRegex(ValueError, 'record_path'): self.check(c)
        c = fixture(ENTRY); c[3]['path'] = AUTO
        with self.assertRaisesRegex(ValueError, 'record_receipt_shape'): self.check(c)

    def test_reject_wrong_folio_or_source(self):
        c = fixture(ENTRY); c[3]['pdf_pages'] = '185-186'
        with self.assertRaisesRegex(ValueError, 'record_scope'): self.check(c)
        c = fixture(AUTO); c[3]['pdf_sha256'] = 'd'*64
        with self.assertRaisesRegex(ValueError, 'verified_source_confirm'): self.check(c)

    def test_exact_embedded_registration(self):
        c = fixture(ENTRY); c[0]['registration']['contiguous_advance'] = 0
        with self.assertRaisesRegex(ValueError, 'receipt_registration_identity'): self.check(c)
        c = fixture(ENTRY); c[0]['registration']['baseline_sha256'] = 'd'*64
        with self.assertRaisesRegex(ValueError, 'receipt_registration_identity'): self.check(c)

    def test_exact_integer_counts_and_credit(self):
        c = fixture(AUTO); c[0]['registration_count'] = True
        with self.assertRaisesRegex(ValueError, 'registration_count'): self.check(c)
        for path, key in [(ENTRY, 'global_page_credit'), (AUTO, 'global_pages_advanced')]:
            c = fixture(path); c[0][key] = False
            with self.assertRaisesRegex(ValueError, 'global_page_credit'): self.check(c)

    def test_false_readback(self):
        for path in (ENTRY, AUTO):
            for key, value in fixture(path)[0].items():
                if value is True:
                    c = fixture(path); c[0][key] = 1
                    with self.assertRaisesRegex(ValueError, 'readback_flags'): self.check(c)

    def test_wrong_parent_or_semantic_pin(self):
        c = fixture(ENTRY); c[0]['prior_blob'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'parent_snapshot_pin'): self.check(c)
        c = fixture(AUTO); c[0]['semantic_blob'] = 'd'*40
        with self.assertRaisesRegex(ValueError, 'semantic_identity'): self.check(c)

    def test_manifest_mutation_or_bad_append(self):
        c = fixture(ENTRY); c[2]['unrelated'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'unrelated_manifest_change'): self.check(c, True)
        c = fixture(AUTO); c[2][REGS] = []
        with self.assertRaisesRegex(ValueError, 'non_append_registration'): self.check(c, True)

    def test_missing_or_altered_original_archive(self):
        c = fixture(AUTO); c[5] = None
        with self.assertRaisesRegex(ValueError, 'original_prewrite_zip_required'): self.check(c)
        c = fixture(AUTO); c[5] += b'altered'
        with self.assertRaisesRegex(ValueError, 'prewrite_zip_digest_mismatch'): self.check(c)

    def test_actual_transition_binding(self):
        for path in (ENTRY, AUTO):
            r, before, after, confirm, journal, archive = fixture(path)
            tx = dict(index_commit=r['index_commit'], confirm=confirm, prewrite_journal_artifact=journal,
                      historical_prewrite_zip_artifact=archive)
            tr = dict(status='new_or_changed_verified_registration', index_commit=r['index_commit'],
                      index_parent=confirm['commit_sha'], index_pointer='/'+REGS+'/0')
            def check():
                return verify_artifact_bundle(r, encode(r), encode(after), MANIFEST, tx, tr, encode(before),
                                              parse=json.loads, artifact=lambda a: a)
            self.assertFalse(check()['formal_acceptance'])
            tr['index_parent'] = 'd'*40
            with self.assertRaisesRegex(ValueError, 'direct_semantic_index_successor'): check()
            tr['index_parent'] = confirm['commit_sha']; tr['index_pointer'] = '/'+REGS+'/1'
            with self.assertRaisesRegex(ValueError, 'actual_index_pointer'): check()


if __name__ == '__main__':
    unittest.main()
