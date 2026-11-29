"""Synthetic adversarial structural tests; no source/book acceptance implied."""
import copy
import unittest
from corporate_duplicate_folios import PAIRS, SOURCE, validate


class DuplicateFolios(unittest.TestCase):
    def setUp(self):
        self.source = dict(SOURCE)
        self.pages = []
        self.pins = {}
        for n, (folio, original, identical) in PAIRS.items():
            a = f'{original:064x}'
            b = a if identical else f'{n:064x}'
            self.pins.update({original: a, n: b})
            fid = f'field.{folio}'
            self.pages.extend([
                {'pdf': original, 'printed': folio, 'disposition': 'mechanical',
                 'image_review': 'synthetic', 'heading': 'synthetic', 'fields': [{'id': fid}]},
                {'pdf': n, 'printed': folio, 'disposition': 'duplicate_scan',
                 'fields': [], 'no_page_credit': True, 'reason': 'synthetic comparison',
                 'image_review': 'synthetic', 'heading': 'synthetic',
                 'duplicate_review': {'primary_pdf': original, 'same_printed_content_reviewed': True,
                    'distinct_mechanics_absent': True, 'primary_field_ids': [fid],
                    'primary_pixel_sha256': a, 'duplicate_pixel_sha256': b,
                    'review_basis': 'synthetic only'}}])

    def check(self):
        return validate(self.source, self.pages, self.pins)

    def reject(self):
        with self.assertRaises(ValueError):
            self.check()

    def test_positive_structure(self):
        self.assertEqual(self.check(), set(PAIRS))
        self.assertEqual(validate(self.source, self.pages, structural_only=True), set(PAIRS))

    def test_missing_duplicate(self):
        self.pages.pop()
        self.reject()

    def test_wrong_source(self):
        self.source['sha256'] = '0'*64
        self.reject()

    def test_other_sources_unchanged(self):
        self.assertEqual(validate({'id':'other'}, []), set())

    def test_wrong_folio(self):
        self.pages[1]['printed'] = 6
        self.reject()

    def test_wrong_primary(self):
        self.pages[1]['duplicate_review']['primary_pdf'] = 7
        self.reject()

    def test_unreviewed_primary(self):
        self.pages[0]['image_review'] = ''
        self.reject()

    def test_distinct_mechanics_unresolved(self):
        self.pages[1]['duplicate_review']['distinct_mechanics_absent'] = False
        self.reject()

    def test_hidden_primary_field(self):
        self.pages[0]['fields'].append({'id':'another'})
        self.reject()

    def test_duplicate_new_field(self):
        self.pages[1]['fields'] = [{'id':'extra'}]
        self.reject()

    def test_actual_pixels_required(self):
        self.pins = {}
        self.reject()

    def test_actual_pixels_mismatch(self):
        self.pins[8] = 'f'*64
        self.reject()

    def test_alternate_scan_cannot_claim_identical_pixels(self):
        p = self.pages[3]['duplicate_review']
        p['duplicate_pixel_sha256'] = p['primary_pixel_sha256']
        self.pins[22] = self.pins[21]
        self.reject()

    def test_no_credit_required(self):
        self.pages[1]['no_page_credit'] = False
        self.reject()

    def test_unrelated_duplicate_rejected(self):
        p = copy.deepcopy(self.pages[1]); p['pdf'] = 99
        self.pages.append(p)
        self.reject()

    def test_duplicate_pdf_row_rejected(self):
        self.pages.append(copy.deepcopy(self.pages[0]))
        self.reject()

if __name__ == '__main__':
    unittest.main()
