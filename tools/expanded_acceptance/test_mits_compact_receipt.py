"""Synthetic regressions for the narrow compact receipt diagnostic."""
import io
import unittest
import zipfile
from copy import deepcopy
from mits_compact_receipt import archive, sha, load, parse, page_range, registration, SOURCE, SOURCE_SHA, PRE


def packed(names, prefix=''):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        if prefix:
            z.writestr(prefix, b'')
        for n in names:
            z.writestr(prefix + n, n.encode())
    return b.getvalue()


class CompactTests(unittest.TestCase):
    def test_exact_root_members(self):
        raw = packed(sorted(PRE))
        self.assertEqual(set(archive(raw, sha(raw), PRE)), PRE)

    def test_exact_prefixed_members(self):
        raw = packed(sorted(PRE), 'journal/')
        self.assertEqual(set(archive(raw, sha(raw), PRE)), PRE)

    def test_wrong_pin(self):
        raw = packed(sorted(PRE))
        with self.assertRaisesRegex(ValueError, 'archive_pin'):
            archive(raw, '0'*64, PRE)

    def test_extra_or_missing_member(self):
        for ns in [PRE | {'extra'}, PRE - {'plan.json'}, PRE | {'../plan.json'}]:
            raw = packed(sorted(ns))
            with self.assertRaisesRegex(ValueError, 'member_schema'):
                archive(raw, sha(raw), PRE)

    def test_duplicate_json_yaml(self):
        for f, raw in [(load, b'{"x":1,"x":2}'), (parse, b'x: 1\nx: 2\n')]:
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                f(raw)

    def test_page_ranges(self):
        self.assertEqual(page_range('5'), [5, 5])
        self.assertEqual(page_range('5-6'), [5, 6])
        for raw in ['0', '6-5', '5,9', '05', '5-6-7', 5]:
            with self.assertRaises(ValueError):
                page_range(raw)

    def test_registration_and_mutations(self):
        e = dict(record_id='synthetic', path='rules/test.yml', commit='1'*40,
                 blob='2'*40, gate='verified', global_page_credit=0)
        m = dict(id=SOURCE, source_pdf_sha256=SOURCE_SHA, catalog_number='FASA7907',
                 edition='SR3', publisher='FASA Corporation',
                 verified_source_specific_rule_sections=[dict(e, section='Synthetic fixture')])
        self.assertEqual(registration(m, e)[0], 0)
        for key, val in [('edition','SR2'), ('publisher','other'), ('source_pdf_sha256','0'*64)]:
            bad = deepcopy(m); bad[key] = val
            with self.assertRaises(ValueError):
                registration(bad, e)
        for key, val in [('gate','pending'), ('global_page_credit',False), ('blob','3'*40), ('section','')]:
            bad = deepcopy(m); bad['verified_source_specific_rule_sections'][0][key] = val
            with self.assertRaises(ValueError):
                registration(bad, e)
        bad = deepcopy(m); bad['verified_source_specific_rule_sections'] *= 2
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            registration(bad, e)


if __name__ == '__main__':
    unittest.main()
