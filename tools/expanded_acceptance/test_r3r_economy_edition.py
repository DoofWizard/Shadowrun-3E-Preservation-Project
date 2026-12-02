"""Exact existing catalog and legal-publisher identities; no receipt waiver."""
import copy
import unittest
from source_edition import (record_edition_matches, RIGGER_ECONOMY_ID,
                            RIGGER_ECONOMY_SCOPE, RIGGER_CATALOG_RECORDS)
from validator import R3R_SHEET_SOURCE


class EconomyEditionTests(unittest.TestCase):
    def test_eagle_catalog(self):
        self.assertEqual(RIGGER_CATALOG_RECORDS['equipment.vehicles.r3-revised-eagle-market-economy-p191'],
                         ('191', '193'))

    def test_legal_publisher(self):
        source = R3R_SHEET_SOURCE
        record = {'id': RIGGER_ECONOMY_ID, 'source': source['id'],
                  'edition_scope': RIGGER_ECONOMY_SCOPE, 'printed_pages': '72,74',
                  'pdf_pages': '74,76', 'content_class': ['rule_exact'],
                  'data': {'publication': {'title': 'Rigger 3 Revised', 'publisher': 'FanPro LLC',
                      'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition, revised first printing 2003',
                      'original_pdf_sha256': source['sha256']}}}
        self.assertTrue(record_edition_matches(source, record))
        for key, bad in [('id', 'unknown'), ('source', 'other'), ('printed_pages', '72-74'),
                         ('pdf_pages', '74-76'), ('content_class', ['equipment_stat']),
                         ('edition_scope', RIGGER_ECONOMY_SCOPE + ' SR2')]:
            self.assertFalse(record_edition_matches(source, dict(record, **{key: bad})))
        for key in record['data']['publication']:
            changed = copy.deepcopy(record)
            changed['data']['publication'][key] = 'wrong'
            self.assertFalse(record_edition_matches(source, changed))
        for key in ('source_pdf_sha256', 'catalog', 'sha256'):
            changed = copy.deepcopy(record)
            changed['data']['publication'][key] = 'wrong'
            self.assertFalse(record_edition_matches(source, changed))
        for key, bad in [('edition', 'SR2'), ('sha256', '0' * 64), ('physical_pages', '210')]:
            self.assertFalse(record_edition_matches(dict(source, **{key: bad}), record))
