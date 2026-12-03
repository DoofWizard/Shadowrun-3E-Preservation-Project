"""Synthetic SUT index-envelope regression; not original custody evidence."""
import copy
import json
import unittest

from inline_index_receipt import blob, digest, verify, verify_bytes
from source_index_receipts import CC, CC_SHA, CC_SUT_PATH, CC_SUT_ID


def art(raw):
    import base64
    return {'original_locator': 'synthetic only', 'sha256': digest(raw),
            'bytes_base64': base64.b64encode(raw).decode()}


class SUTReceipt(unittest.TestCase):
    def setUp(self):
        self.old, self.new = b'old manifest\n', b'new manifest\n'
        self.commit, self.parent = 'a'*40, 'b'*40
        self.confirm = dict(protocol='sr3-gate/v1', status='verified', source='source.cc',
                            pdf_sha256=CC_SHA, path=CC_SUT_PATH, record_id=CC_SUT_ID,
                            printed_pages='105-106', pdf_pages='106-107',
                            commit_sha=self.parent, readback_blob_sha='c'*40, expected_blob_sha='c'*40)
        self.receipt = dict(catalog='FASA7908', confirm=copy.deepcopy(self.confirm), confirm_exit=0,
                            counts=dict(accepted_books=0, confirmed_indexed_transactions=1, global_pages=0,
                                        independent_acceptance=0, new_unique_mechanical_qualifications_published=1),
                            date='2026-12-03', index=dict(after_blob=blob(self.new), before_blob=blob(self.old),
                                commit=self.commit, exact_commit_and_live_readback=True, readback_seconds=0.1, write_seconds=0.1),
                            mode='synthetic', prepare_recheck=dict(exact_plan_fields=True, exit=0),
                            prior_archive_readback='byte-identical', prior_journal_sha256='d'*64,
                            prior_original_visual_review_reused=True, recovery_decide={},
                            semantic_create=dict(commit=self.parent, exact_readback=True, readback_bytes=10,
                                readback_seconds=0.1, seconds=0.1), source='source.cc', source_bytes=80954335,
                            source_sha256=CC_SHA, source_verify=dict(command='fixture', exit=0, seconds=0.1,
                                status='source_pdf_hash_verified'), start_head='e'*40, transport={})

    def check(self, receipt=None, prior=None):
        return verify_bytes(json.dumps(self.receipt if receipt is None else receipt).encode(), self.new,
                            CC, self.commit, blob(self.new), blob(self.old) if prior is None else prior,
                            confirm=self.confirm)

    def test_exact_nested_shape(self):
        r = self.check()
        self.assertEqual(r['schema'], 'cc-sut-nested-index-receipt/v1')
        self.assertTrue(r['receipt_prior_blob_checked'])
        self.assertFalse(r['formal_acceptance'])

    def test_reject_corruption(self):
        for label, change in (
            ('missing_index', lambda r: r.pop('index')),
            ('extra_alias', lambda r: r.update(status='indexed')),
            ('wrong_source', lambda r: r.update(source_sha256='0'*64)),
            ('wrong_confirm', lambda r: r['confirm'].update(status='preflighted')),
            ('false_readback', lambda r: r['index'].update(exact_commit_and_live_readback=False)),
            ('wrong_snapshot', lambda r: r['index'].update(after_blob='0'*40)),
            ('wrong_parent', lambda r: r['index'].update(before_blob='0'*40)),
            ('false_prepare', lambda r: r['prepare_recheck'].update(exact_plan_fields=False)),
            ('wrong_credit', lambda r: r['counts'].update(global_pages=1)),
            ('bool_credit', lambda r: r['counts'].update(global_pages=False)),
            ('wrong_scope', lambda r: r['confirm'].update(path='rules/other.yml')),
        ):
            r = copy.deepcopy(self.receipt)
            change(r)
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.check(r)

    def test_wrapper_fetches_parent(self):
        fixture = self
        class Git:
            def read(self, path, ref):
                if path != CC:
                    raise AssertionError(path)
                return {fixture.commit: fixture.new, fixture.parent: fixture.old}[ref]
        transaction = dict(index_commit=self.commit, confirm=self.confirm,
                           historical_index_receipt_artifact=art(json.dumps(self.receipt).encode()),
                           historical_index_snapshot_artifact=art(self.new))
        transition = dict(status='new_or_changed_verified_registration', index_commit=self.commit,
                          index_parent=self.parent, index_pointer='/verified/0')
        self.assertTrue(verify(Git(), CC, transaction, transition)['receipt_prior_blob_checked'])
        self.old = b'altered parent\n'
        with self.assertRaisesRegex(ValueError, 'cc_sut_parent_blob_mismatch'):
            verify(Git(), CC, transaction, transition)


if __name__ == '__main__':
    unittest.main()
