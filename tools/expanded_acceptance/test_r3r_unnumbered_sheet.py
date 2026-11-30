"""Synthetic regression tests for one source-pinned physical-only folio."""
import copy
import unittest

from validator import (R3R_SHEET_SOURCE, R3R_SHEET_PATH, R3R_SHEET_SCOPE, R3R_SHEET_LABEL,
                       r3r_sheet_location, r3r_sheet_review, r3r_sheet_record, r3r_sheet_binding,
                       assess, Blocked, encoded, PROTOCOL)
from blocker_triage import scan


class UnnumberedSheetTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(R3R_SHEET_SOURCE)
        self.field = {'id': 'sheet-operand', 'heading': 'Optempo', 'class': 'rule_exact',
                      'kind': 'rule', 'lineage': 'preserved_variant', 'value': 'Maintenance Cost'}
        self.page = {'pdf': 208, 'printed': None, 'heading': 'Vehicle Record Sheet',
                     'unnumbered_label': R3R_SHEET_LABEL, 'image_review': 'synthetic',
                     'disposition': 'mechanical', 'fields': [self.field]}
        self.record = {'source': self.source['id'], 'id': 'rule.vehicles.r3-revised-optempo-record-sheet-conflict-pdf208',
                       'edition_scope': R3R_SHEET_SCOPE, 'printed_pages': R3R_SHEET_LABEL, 'pdf_pages': '208',
                       'content_class': ['rule_exact'], 'data': {
                           'publication': {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                                           'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                                           'source_pdf_sha256': self.source['sha256']},
                           'original_sheet': {'heading': 'Vehicle Record Sheet', 'printed_folio': None,
                                              'physical_pdf_page': 208, 'optempo_cost_formula': {'numerator': 'Maintenance Cost', 'divisor': 100000}}}}
        self.binding = {'path': R3R_SHEET_PATH, 'pointer': '/data/original_sheet/optempo_cost_formula/numerator'}

    def bound(self):
        return r3r_sheet_binding(self.source, self.page, self.binding, self.field, self.record)

    def test_positive(self):
        self.assertTrue(self.bound())
        self.binding['pointer'] = '/data/original_sheet/optempo_cost_formula/divisor'
        self.assertTrue(self.bound())

    def test_source_pin_rejects_all_changed_identity_fields(self):
        for k in R3R_SHEET_SOURCE:
            with self.subTest(k=k):
                self.assertFalse(r3r_sheet_review({**self.source, k: 'wrong'}, self.page))

    def test_false_folio_label_heading_or_disposition(self):
        for k, v in [('printed', 206), ('pdf', 209), ('pdf', '208'), ('unnumbered_label', 'unnumbered'),
                     ('heading', 'Other sheet'), ('image_review', ''), ('disposition', 'zero_rules')]:
            with self.subTest(k=k, v=v):
                self.assertFalse(r3r_sheet_review(self.source, {**self.page, k: v}))

    def test_fake_record_folio_edition_class_or_source(self):
        for k, v in [('printed_pages', '206'), ('pdf_pages', '207-208'), ('edition_scope', 'SR2'),
                     ('source', 'source.r3'), ('id', 'rule.other'), ('content_class', ['campaign_guidance'])]:
            with self.subTest(k=k):
                self.assertFalse(r3r_sheet_record(self.source, R3R_SHEET_PATH, {**self.record, k: v}))

    def test_nested_folio_and_source_identity(self):
        for k, v in [('printed_folio', 206), ('physical_pdf_page', '208'), ('heading', 'Other')]:
            with self.subTest(k=k):
                r = copy.deepcopy(self.record); r['data']['original_sheet'][k] = v
                self.assertFalse(r3r_sheet_record(self.source, R3R_SHEET_PATH, r))
        for k in ('source_pdf_sha256', 'source_id', 'original_file_sha256', 'catalog_number'):
            with self.subTest(k=k):
                r = copy.deepcopy(self.record); r['data']['publication'][k] = 'wrong'
                self.assertFalse(r3r_sheet_record(self.source, R3R_SHEET_PATH, r))

    def test_wrong_path_pointer_or_mode(self):
        for k, v in [('path', 'rules/other.yml'), ('pointer', '/summary'),
                     ('pointer', '/data/compared_original_rule/numerator'), ('mode', 'sr3-accepted-core-equivalence/v1')]:
            with self.subTest(k=k):
                self.assertFalse(r3r_sheet_binding(self.source, self.page, {**self.binding, k: v}, self.field, self.record))

    def test_worksheet_operand_cannot_claim_effective_precedence(self):
        self.field['lineage'] = 'sr3_effective'
        self.assertFalse(self.bound())

    def test_triage_does_not_clear_missing_receipt(self):
        review = {'protocol': PROTOCOL, 'source': self.source, 'reviewer': 'synthetic R',
                  'pages': [self.page], 'expected_printed_folios': [], 'unrepresented_printed': [],
                  'contradictions': [], 'unresolved_fields': []}
        e = {'protocol': PROTOCOL, 'custodian': 'synthetic C', 'transactions': {}}
        codes = {x['code'] for x in scan(review, {'sheet-operand': self.binding}, e)['blockers']}
        self.assertIn('no_accepted_transaction_evidence', codes)
        self.assertIn('physical_page_coverage_unproven', codes)
        self.assertNotIn('unsupported_unnumbered_mechanics', codes)
        self.page['printed'] = 206
        codes = {x['code'] for x in scan(review, {'sheet-operand': self.binding}, e)['blockers']}
        self.assertIn('r3r_sheet_exact_unnumbered_review_required', codes)

    def test_actual_assess_cannot_use_partial_inventory(self):
        class G:
            def read(_, path):
                return encoded({'id': R3R_SHEET_SOURCE['id'], 'source_pdf_sha256': R3R_SHEET_SOURCE['sha256'],
                                'catalog_number': 'FanPro10662', 'publisher': 'FanPro', 'edition': 'Shadowrun Third Edition'})
        review = {'protocol': PROTOCOL, 'source': self.source, 'reviewer': 'synthetic R',
                  'pages': [self.page], 'unresolved_fields': []}
        with self.assertRaisesRegex(Blocked, 'missing_duplicate_or_unordered_pdf_page'):
            assess(G(), review, {'sheet-operand': self.binding}, {'protocol': PROTOCOL, 'custodian': 'synthetic C'}, self.source['sha256'], 210)


if __name__ == '__main__':
    unittest.main()
