"""Exact original folio exception; no waiver of historical or inventory gates."""
import copy
import unittest
from validator import (R3R_SHEET_SOURCE, R3R_SENSOR_ID, R3R_SENSOR_PATH, R3R_SENSOR_SCOPE,
                       r3r_sensor_record, r3r_sensor_folio_valid, assess, Blocked, encoded, PROTOCOL)


class SensorFolioTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(R3R_SHEET_SOURCE)
        self.art = dict(pdf=33, printed=None, disposition='zero_rules', fields=[],
                        reason='Unnumbered illustration', image_review='synthetic')
        self.record = dict(id=R3R_SENSOR_ID, source=self.source['id'], edition_scope=R3R_SENSOR_SCOPE,
                           printed_pages='30-32', pdf_pages='32-34', content_class=['rule_exact'],
                           data={'provenance': dict(publication='Rigger 3 Revised', publisher='FanPro',
                                  catalog_number='FanPro10662', edition='Shadowrun Third Edition',
                                  source_pdf_sha256=self.source['sha256'])})

    def test_exact_mapping(self):
        self.assertTrue(r3r_sensor_folio_valid(self.source, self.art))
        self.assertTrue(r3r_sensor_folio_valid(self.source, {'pdf': 32, 'printed': 30}))
        self.assertTrue(r3r_sensor_folio_valid(self.source, {'pdf': 34, 'printed': 32}))
        self.assertFalse(r3r_sensor_folio_valid(self.source, {'pdf': 35, 'printed': 31}))
        self.assertFalse(r3r_sensor_folio_valid(self.source, {'pdf': 32, 'printed': 31}))
        self.assertFalse(r3r_sensor_folio_valid(self.source, {'pdf': 34, 'printed': 31}))

    def test_artwork_must_have_explicit_disposition(self):
        for k, v in [('printed', 31), ('pdf', 33.0), ('disposition', 'mechanical'),
                     ('disposition', 'owner_omission'), ('fields', [{'id': 'fake'}]),
                     ('image_review', ''), ('reason', '')]:
            self.assertFalse(r3r_sensor_folio_valid(self.source, {**self.art, k: v}))
        self.assertTrue(r3r_sensor_folio_valid({**self.source, 'sha256': 'different'}, self.art))

    def test_record_exact_identity(self):
        self.assertTrue(r3r_sensor_record(self.source, R3R_SENSOR_PATH, self.record))
        for k, v in [('id', 'other'), ('source', 'source.r3'), ('edition_scope', 'SR2'),
                     ('printed_pages', '30-31'), ('pdf_pages', '32-33'), ('content_class', ['rule_procedure'])]:
            self.assertFalse(r3r_sensor_record(self.source, R3R_SENSOR_PATH, {**self.record, k: v}))
        self.assertFalse(r3r_sensor_record(self.source, 'rules/other.yml', self.record))
        for k in self.source:
            self.assertFalse(r3r_sensor_record({**self.source, k: 'wrong'}, R3R_SENSOR_PATH, self.record))
        for k in self.record['data']['provenance']:
            bad = copy.deepcopy(self.record); bad['data']['provenance'][k] = 'wrong'
            self.assertFalse(r3r_sensor_record(self.source, R3R_SENSOR_PATH, bad))
        bad = copy.deepcopy(self.record); bad['data']['edition'] = 'SR2'
        self.assertFalse(r3r_sensor_record(self.source, R3R_SENSOR_PATH, bad))

    def test_partial_inventory_still_blocked(self):
        class G:
            def read(_, path):
                return encoded({'id': R3R_SHEET_SOURCE['id'], 'source_pdf_sha256': R3R_SHEET_SOURCE['sha256'],
                                'catalog_number': 'FanPro10662', 'publisher': 'FanPro', 'edition': 'Shadowrun Third Edition'})
        review = dict(protocol=PROTOCOL, source=self.source, reviewer='synthetic reviewer',
                      pages=[self.art], unresolved_fields=[])
        with self.assertRaisesRegex(Blocked, 'missing_duplicate_or_unordered_pdf_page'):
            assess(G(), review, {}, {'protocol': PROTOCOL, 'custodian': 'synthetic custodian'}, self.source['sha256'], 210)
