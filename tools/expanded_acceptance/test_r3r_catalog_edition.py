"""Exact observed catalog edition-scope fixtures, not source acceptance."""
import copy
import unittest
from source_edition import (record_edition_matches, RIGGER_CATALOG_SCOPE,
                            RIGGER_CATALOG_SHA, RIGGER_CATALOG_RECORDS)
from validator import R3R_SHEET_SOURCE


class CatalogEditionTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(R3R_SHEET_SOURCE)
        self.records = [dict(id=rid, source=self.source['id'],
                             edition_scope=RIGGER_CATALOG_SCOPE,
                             printed_pages=pages[0], pdf_pages=pages[1],
                             content_class=['equipment_stat'], data={'publication': {
                                 'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                                 'catalog': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                                 'sha256': RIGGER_CATALOG_SHA}})
                        for rid, pages in RIGGER_CATALOG_RECORDS.items()]

    def test_three_exact_scopes(self):
        for r in self.records:
            self.assertTrue(record_edition_matches(self.source, r))

    def test_bad_review_source(self):
        for k, v in (('edition', 'SR2'), ('physical_pages', 209),
                     ('physical_pages', '210'), ('sha256', '0'*64)):
            self.assertFalse(record_edition_matches({**self.source, k: v}, self.records[0]))

    def test_bad_record_scope(self):
        for k, v in (('id', 'other'), ('id', []), ('source', 'source.r3'),
                     ('printed_pages', '186'), ('pdf_pages', '188'),
                     ('content_class', ['rule_exact']), ('edition_scope', RIGGER_CATALOG_SCOPE+' / SR2')):
            self.assertFalse(record_edition_matches(self.source, {**self.records[0], k: v}))

    def test_full_publication_required(self):
        for k in self.records[0]['data']['publication']:
            r = copy.deepcopy(self.records[0]); del r['data']['publication'][k]
            self.assertFalse(record_edition_matches(self.source, r))
            r = copy.deepcopy(self.records[0]); r['data']['publication'][k] = 'wrong'
            self.assertFalse(record_edition_matches(self.source, r))
        for k in ('catalog_number', 'source_pdf_sha256', 'source_id'):
            r = copy.deepcopy(self.records[0]); r['data']['publication'][k] = 'contradiction'
            self.assertFalse(record_edition_matches(self.source, r))

    def test_no_fallback_to_unpinned_label(self):
        r = copy.deepcopy(self.records[0]); del r['data']['publication']
        self.assertFalse(record_edition_matches(self.source, r))
