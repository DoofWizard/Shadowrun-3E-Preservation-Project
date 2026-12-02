"""Edition-only regression: exact registered numbered-page labels."""
import copy
import unittest

from source_edition import RIGGER_NUMBERED_RECORDS, record_edition_matches
from validator import R3R_SHEET_SOURCE


class NumberedEditionTests(unittest.TestCase):
    def record(self, rid, entry):
        scope, printed, pdf, cls, has_id = entry
        pub = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
               'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
               'source_pdf_sha256': R3R_SHEET_SOURCE['sha256']}
        if has_id:
            pub['source_id'] = R3R_SHEET_SOURCE['id']
        return {'id': rid, 'source': R3R_SHEET_SOURCE['id'], 'edition_scope': scope,
                'printed_pages': printed, 'pdf_pages': pdf, 'content_class': [cls],
                'data': {'publication': pub}}

    def test_exact_numbered_records(self):
        self.assertEqual(len(RIGGER_NUMBERED_RECORDS), 16)
        for rid, entry in RIGGER_NUMBERED_RECORDS.items():
            r = self.record(rid, entry)
            with self.subTest(rid=rid):
                self.assertTrue(record_edition_matches(R3R_SHEET_SOURCE, r))
                for field, bad in [('id', 'unknown'), ('printed_pages', 42),
                                   ('pdf_pages', '999'), ('content_class', ['other']),
                                   ('edition_scope', entry[0] + ' SR2'), ('source', 'other')]:
                    changed = dict(r, **{field: bad})
                    self.assertFalse(record_edition_matches(R3R_SHEET_SOURCE, changed))
                for field in r['data']['publication']:
                    changed = copy.deepcopy(r)
                    changed['data']['publication'].pop(field)
                    self.assertFalse(record_edition_matches(R3R_SHEET_SOURCE, changed))
                for alias in ('catalog', 'sha256', 'original_file_sha256'):
                    changed = copy.deepcopy(r)
                    changed['data']['publication'][alias] = 'wrong'
                    self.assertFalse(record_edition_matches(R3R_SHEET_SOURCE, changed))
                for field, bad in [('sha256', '0' * 64), ('edition', 'SR2'),
                                   ('physical_pages', '210'), ('physical_pages', 209)]:
                    self.assertFalse(record_edition_matches(dict(R3R_SHEET_SOURCE, **{field: bad}), r))
