"""Regression tests for exact historical scope and fail-closed dispatch."""
import unittest
from unittest.mock import Mock

from sota63_nov30_readbacks import MANIFEST, SAMPLES, REVERSE, BINDER, SCOPES, ROUNDING_SCOPE, applies, same, verify


class Nov30ReceiptTests(unittest.TestCase):
    def test_exact_revision_dispatch(self):
        for path, scope in SCOPES.items():
            confirm = {'path':path,'commit_sha':scope[3]}
            self.assertTrue(applies(MANIFEST, {}, confirm))
            self.assertFalse(applies('sources/manifests/StateOfTheArt2064.yml', {}, confirm))
            self.assertFalse(applies(MANIFEST, {}, dict(confirm,path='unrelated.yml')))
            self.assertFalse(applies(MANIFEST, {}, dict(confirm,commit_sha='0'*40)))

    def test_wrong_revision_does_not_escape_original_format(self):
        for path in (SAMPLES, REVERSE):
            for marker in ('semantic_exact_commit_and_live_readback',
                           'exact_commit_and_live_readback_equals_deterministic_utf8_candidate'):
                self.assertTrue(applies(MANIFEST, {marker:False}, {'path':path,'commit_sha':'0'*40}))

    def test_forged_receipt_rejected_before_git(self):
        for path, scope in SCOPES.items():
            g = Mock()
            with self.assertRaisesRegex(ValueError, 'sota63_nov30_original_receipt_pin'):
                verify(g, {}, b'{}', b'{}', {'confirm':{'path':path,'commit_sha':scope[3]}}, {}, None, None)
            self.assertEqual(g.mock_calls, [])

    def test_binder_old_receipt_cannot_certify_current_revision(self):
        old = SCOPES[BINDER][3]
        new = 'cdbfe9c39e30781ade394ca7658d07e3bc476ea0'
        confirm = {'path':BINDER,'commit_sha':new}
        self.assertFalse(applies(MANIFEST, {'semantic':{'commit':new}}, confirm))
        self.assertTrue(applies(MANIFEST, {'semantic_commit':old}, confirm))
        self.assertTrue(applies(MANIFEST, {}, {'path':BINDER,'commit_sha':old}))

    def test_rounding_receipt_is_not_current_or_binder_revision(self):
        old = ROUNDING_SCOPE[3]
        binder = SCOPES[BINDER][3]
        self.assertTrue(applies(MANIFEST, {}, {'path':BINDER,'commit_sha':old}))
        self.assertTrue(applies(MANIFEST, {'registered_semantic_commit':old}, {'path':BINDER,'commit_sha':binder}))
        self.assertFalse(applies(MANIFEST, {'registered_semantic_commit':old}, {'path':SAMPLES,'commit_sha':'0'*40}))

    def test_typed_values(self):
        for a,b in ((True,1),(False,0),(1,1.0),([25,25],[25,25.0]),({'x':True},{'x':1})):
            self.assertFalse(same(a,b))
        self.assertTrue(same({'b':2,'a':1},{'a':1,'b':2}))


if __name__ == '__main__':
    unittest.main()
