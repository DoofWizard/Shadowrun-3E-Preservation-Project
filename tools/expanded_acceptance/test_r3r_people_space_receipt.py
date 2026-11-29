"""Synthetic tests only. Real archive diagnostic is performed separately."""
import copy
import io
import json
import unittest
import zipfile

from r3r_people_space_receipt import ID, PATH, KEY, MEMBERS, verify
from r3r_replacement_receipts import SOURCE, SHA, REGS, sha, blob


def raw(v):
    return json.dumps(v, sort_keys=True).encode()


def pack(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for k, v in sorted(members.items()):
            z.writestr(k, v)
    return buf.getvalue()


def fixture():
    old_candidate, candidate, baseline = raw({'data': 'old'}), raw({'data': 'new'}), raw({'data': 'new'})
    pins = {'old_semantic': '1'*40, 'old_index': '2'*40, 'semantic': '3'*40, 'index': '4'*40,
            'old_blob': blob(old_candidate), 'semantic_blob': blob(candidate)}
    plan = {'status': 'preflighted', 'protocol': 'sr3-gate/v1', 'source': SOURCE, 'pdf_sha256': SHA,
            'record_id': ID, 'path': PATH, 'printed_pages': '119-120', 'pdf_pages': '121-122',
            'expected_blob_sha': blob(candidate), 'candidate_sha256': sha(candidate), 'immutable_sha256': 'a'*64}
    confirm = {**plan, 'status': 'verified', 'commit_sha': pins['semantic'], 'readback_blob_sha': blob(candidate)}
    pre = {'source-review.json': b'{}', 'baseline.yml': baseline, 'candidate.yml': candidate,
           'plan.json': raw(plan), 'prior-record.json': old_candidate}
    assert set(pre) == MEMBERS
    prewrite = pack(pre)
    common = {'id': ID, 'path': PATH, 'range_printed': [119,120], 'range_pdf': [121,122],
              'content_class': 'rule_exact', 'original_source_sha256': SHA, 'gate': 'verified', 'contiguous_advance': False}
    old = {**common, 'commit': pins['old_semantic'], 'blob': blob(old_candidate), 'candidate_sha256': sha(old_candidate)}
    new = {**common, 'commit': pins['semantic'], 'blob': blob(candidate), 'candidate_sha256': sha(candidate),
           'baseline_sha256': sha(baseline), 'immutable_sha256': plan['immutable_sha256']}
    initial = {'id': SOURCE, 'source_pdf_sha256': SHA, 'catalog_number': 'FanPro10662',
               'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro', REGS: [old]}
    historical = raw(initial)
    before = copy.deepcopy(initial)
    before[REGS].append({'id':'unrelated','path':'other'})
    before_raw = raw(before)
    pins.update(old_index_blob=blob(historical), before_blob=blob(before_raw))
    after = copy.deepcopy(before)
    after[REGS][0] = new
    after[KEY] = {'prior_verified_registration': old, 'current_commit': pins['semantic'], 'current_blob': blob(candidate),
                  'source_verification_manifest_blob': pins['before_blob'], 'source_pdf_verification': 'source_pdf_hash_verified',
                  'prewrite_archive_sha256': sha(prewrite), 'gate': 'verified', 'new_record_count': 0,
                  'corrected_mechanical_fields': 1, 'global_page_credit': 0, 'acceptance': 'coverage_only', 'correction': 'synthetic'}
    after_raw = raw(after)
    pins['after_blob'] = blob(after_raw)
    receipt = {'semantic_commit': pins['semantic'], 'semantic_blob': blob(candidate),
               'semantic_historical_and_live_readback_match': True, 'index_commit': pins['index'],
               'index_blob': pins['after_blob'], 'index_historical_and_live_readback_match': True,
               'indexed_manifest_sha256': sha(after_raw), 'prewrite_sha256': sha(prewrite),
               'new_record_count': 0, 'corrected_mechanical_fields': 1, 'global_page_credit': 0}
    post = {**pre, 'confirm.json': raw(confirm), 'index-receipt.json': raw(receipt), 'indexed-manifest.yml': after_raw}
    return [prewrite, pack(post), before_raw, after_raw, historical, old_candidate], pins


def unpack(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n:z.read(n) for n in z.namelist()}


class PeopleSpaceTests(unittest.TestCase):
    def setUp(self):
        self.args, self.pins = fixture()

    def check(self):
        return verify(*self.args, pins=self.pins, parse=json.loads)

    def receipt_change(self, **changes):
        post = unpack(self.args[1])
        receipt = json.loads(post['index-receipt.json'])
        receipt.update(changes)
        post['index-receipt.json'] = raw(receipt)
        self.args[1] = pack(post)

    def test_positive_is_not_acceptance(self):
        result = self.check()
        self.assertFalse(result['formal_acceptance'])
        self.assertTrue(result['prior_original_receipts_required'])
        self.assertEqual(result['index_pointer'], '/verified_semantic_records/0')

    def test_no_bool_numeric_substitution(self):
        self.receipt_change(global_page_credit=False)
        with self.assertRaisesRegex(ValueError, 'receipt_schema_or_pin'):
            self.check()

    def test_wrong_semantic_pin(self):
        self.receipt_change(semantic_blob='0'*40)
        with self.assertRaisesRegex(ValueError, 'receipt_schema_or_pin'):
            self.check()

    def test_wrong_prewrite_pin(self):
        self.receipt_change(prewrite_sha256='0'*64)
        with self.assertRaisesRegex(ValueError, 'receipt_schema_or_pin'):
            self.check()

    def test_mismatched_prewrite_member(self):
        post = unpack(self.args[1])
        post['baseline.yml'] += b'\n'
        self.args[1] = pack(post)
        with self.assertRaisesRegex(ValueError, 'archive_pair_mismatch'):
            self.check()

    def test_missing_predecessor_pin(self):
        del self.pins['old_index_blob']
        with self.assertRaisesRegex(ValueError, 'pin:old_index_blob'):
            self.check()

    def test_changed_predecessor_bytes(self):
        self.args[5] += b'\n'
        with self.assertRaisesRegex(ValueError, 'git_bytes'):
            self.check()

    def test_no_unrelated_registration_change(self):
        doc = json.loads(self.args[3])
        doc[REGS][1]['path'] = 'changed'
        self.args[3] = raw(doc)
        self.pins['after_blob'] = blob(self.args[3])
        post = unpack(self.args[1])
        post['indexed-manifest.yml'] = self.args[3]
        self.args[1] = pack(post)
        with self.assertRaisesRegex(ValueError, 'unrelated_registration_change'):
            self.check()


if __name__ == '__main__':
    unittest.main()
