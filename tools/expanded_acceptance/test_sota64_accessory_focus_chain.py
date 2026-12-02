import os
import unittest
from pathlib import Path
from unittest.mock import Mock

from sota64_accessory_focus_chain import IDENTITY, HISTORY, SENSORS, FOCUS, changes, verify_history
from validator import Git


class ScopeTests(unittest.TestCase):
    def test_wrong_identity(self):
        for key in IDENTITY:
            with self.assertRaisesRegex(ValueError, 'accessory_focus_scope'):
                verify_history(None,{**IDENTITY,key:None},FOCUS,[])

    def test_wrong_path(self):
        with self.assertRaisesRegex(ValueError, 'accessory_focus_scope'):
            verify_history(None,IDENTITY,'unrelated.yml',[])

    def test_missing_predecessor_archive(self):
        with self.assertRaisesRegex(ValueError, 'complete_chain_required'):
            verify_history(None,IDENTITY,SENSORS,[b'a',b'b'])

    def test_shallow(self):
        g = Mock(); g.run.return_value = b'true\n'
        with self.assertRaisesRegex(ValueError, 'full_history_required'):
            verify_history(g,IDENTITY,FOCUS,[b'a',b'b'])

    def test_unknown_revision(self):
        g = Mock(); g.run.side_effect = [b'false\n',b'unknown\n']
        with self.assertRaisesRegex(ValueError, 'unreviewed_history'):
            verify_history(g,IDENTITY,FOCUS,[b'a',b'b'])

    def test_typed_delta(self):
        self.assertEqual(changes({'data':{'a':True,'b':None}},{'data':{'a':1,'c':None}}),
                         {'/data/a','/data/b','/data/c'})


@unittest.skipUnless(os.environ.get('SOTA64_PRIVATE_RECEIPT_DIR') and os.environ.get('SOTA64_HISTORY_HEAD'),
                     'requires authenticated private originals and history')
class ActualArchiveTests(unittest.TestCase):
    def setUp(self):
        self.git = Git(Path(__file__).resolve().parents[2],os.environ['SOTA64_HISTORY_HEAD'])
        self.d = Path(os.environ['SOTA64_PRIVATE_RECEIPT_DIR'])

    def archives(self,path):
        names = ['SOTA64-20261127-sensor-options-prewrite.zip','SOTA64-20261127-sensor-options-confirmed-indexed.zip',
                 'SOTA64-20261201-armor-hit-prewrite.zip','SOTA64-20261201-armor-hit-confirmed.zip'] if path == SENSORS else [
                     'SOTA64-20261130-adept-focus-recipient-prewrite.zip','SOTA64-20261130-adept-focus-recipient-confirmed.zip']
        return [(self.d/n).read_bytes() for n in names]

    def test_actual_original_chains(self):
        for path in HISTORY:
            r = verify_history(self.git,IDENTITY,path,self.archives(path))
            self.assertEqual(len(r['revisions']),len(HISTORY[path]))
            self.assertFalse(r['formal_acceptance']); self.assertFalse(r['legacy_predecessor_accepted'])
            self.assertTrue(all(x['prepare_rechecked'] and x['confirm_rechecked'] for x in r['revisions']))
            if path == SENSORS:
                self.assertEqual([x['historical_pointer'] for x in r['revisions']],
                                 ['/verified_semantic_records/22','/verified_semantic_records/23'])
                self.assertEqual(r['live_pointer'],'/verified_semantic_records/23')

    def test_tampered_archive(self):
        a = self.archives(FOCUS); a[1] += b'x'
        with self.assertRaisesRegex(ValueError,'archive_pin'):
            verify_history(self.git,IDENTITY,FOCUS,a)

    def test_reordered_originals(self):
        a = self.archives(SENSORS)
        with self.assertRaisesRegex(ValueError,'archive_pin'):
            verify_history(self.git,IDENTITY,SENSORS,a[2:]+a[:2])

    def test_wrong_scope_archive(self):
        with self.assertRaisesRegex(ValueError,'archive_pin'):
            verify_history(self.git,IDENTITY,FOCUS,self.archives(SENSORS)[:2])


if __name__ == '__main__': unittest.main()
