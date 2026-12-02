"""Fail-closed scope and optional real, privately supplied archive tests."""
import os
import unittest
from pathlib import Path
from unittest.mock import Mock

from mits_astral_security_receipts import (IDENTITY, HISTORY, WARD, PATROL, SKILLS,
                                           scope, verify_history)
from validator import Git


class ScopeTests(unittest.TestCase):
    def test_supported_paths(self):
        for path in (WARD, PATROL, SKILLS):
            self.assertTrue(scope(IDENTITY, path))

    def test_wrong_identity(self):
        for key in IDENTITY:
            self.assertFalse(scope({**IDENTITY, key: None}, WARD))
        self.assertFalse(scope({**IDENTITY, 'physical_pages': '178'}, WARD))

    def test_wrong_path(self):
        self.assertFalse(scope(IDENTITY, 'rules/magic/other.yml'))
        with self.assertRaisesRegex(ValueError, 'source_or_path'):
            verify_history(None, IDENTITY, 'rules/magic/other.yml', [])

    def test_incomplete_chain(self):
        with self.assertRaisesRegex(ValueError, 'original_chain_required'):
            verify_history(None, IDENTITY, WARD, [b'a', b'b'])

    def test_shallow_history(self):
        git = Mock()
        git.run.return_value = b'true\n'
        with self.assertRaisesRegex(ValueError, 'full_history_required'):
            verify_history(git, IDENTITY, PATROL, [b'a', b'b'])

    def test_changed_history(self):
        git = Mock()
        git.run.side_effect = [b'false\n', b'unknown revision\n']
        with self.assertRaisesRegex(ValueError, 'unreviewed_path_history'):
            verify_history(git, IDENTITY, PATROL, [b'a', b'b'])


@unittest.skipUnless(os.environ.get('MITS_PRIVATE_RECEIPT_DIR') and os.environ.get('MITS_HISTORY_HEAD'),
                     'requires authenticated private originals and history')
class ActualArchiveTests(unittest.TestCase):
    def setUp(self):
        self.git = Git(Path(__file__).resolve().parents[2], os.environ['MITS_HISTORY_HEAD'])
        self.d = Path(os.environ['MITS_PRIVATE_RECEIPT_DIR'])
        self.scopes = {WARD: ('MitS-wards-20261201', 'MitS-20261201-ward-masking'),
                       PATROL: ('MitS-astral-patrol-table-20261201',),
                       SKILLS: ('MitS-awakened-skills-20261201',)}

    def archives(self, path):
        return [(self.d / (name + '-' + kind + '.zip')).read_bytes()
                for name in self.scopes[path] for kind in ('prewrite', 'confirmed')]

    def test_actual_original_chains(self):
        for path in self.scopes:
            result = verify_history(self.git, IDENTITY, path, self.archives(path))
            self.assertEqual(len(result['revisions']), len(HISTORY[path]))
            self.assertFalse(result['formal_acceptance'])
            self.assertFalse(result['legacy_predecessor_accepted'])
            self.assertEqual(result['global_pages_advanced'], 0)
            self.assertTrue(all(r['present_day_confirm_rechecked'] for r in result['revisions']))

    def test_reordered_originals(self):
        with self.assertRaisesRegex(ValueError, 'archive_pin_mismatch'):
            verify_history(self.git, IDENTITY, WARD, self.archives(WARD)[2:] + self.archives(WARD)[:2])

    def test_tampered_archive(self):
        a = self.archives(PATROL)
        a[1] += b'x'
        with self.assertRaisesRegex(ValueError, 'archive_pin_mismatch'):
            verify_history(self.git, IDENTITY, PATROL, a)

    def test_wrong_source_archive(self):
        with self.assertRaisesRegex(ValueError, 'archive_pin_mismatch'):
            verify_history(self.git, IDENTITY, SKILLS, self.archives(PATROL))


if __name__ == '__main__':
    unittest.main()
