"""Fail-closed exact rule provenance identity; no mechanic or receipt waiver."""
import copy
import unittest
from source_edition import (RIGGER_REVISED, RIGGER_CATALOG_SHA, RIGGER_LABEL,
                            RIGGER_RULE_PROVENANCE_RECORDS, _rule_provenance_edition_matches,
                            record_edition_matches)


class RuleProvenanceEditionTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(zip(('id', 'catalog', 'publisher', 'manifest'), RIGGER_REVISED))
        self.source.update(edition='SR3', sha256=RIGGER_CATALOG_SHA, physical_pages=210)

    def record(self, ident):
        printed, pdf, cls = RIGGER_RULE_PROVENANCE_RECORDS[ident]
        return dict(id=ident, source=self.source['id'],
                    edition_scope='FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
                    printed_pages=printed, pdf_pages=pdf, content_class=[cls],
                    data={'provenance': {'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                           'catalog_number': 'FanPro10662', 'edition': RIGGER_LABEL,
                           'source_pdf_sha256': RIGGER_CATALOG_SHA}})

    def test_exact_inventory_and_classes(self):
        self.assertEqual(len(RIGGER_RULE_PROVENANCE_RECORDS), 12)
        self.assertEqual(sum(v[2] == 'rule_procedure' for v in RIGGER_RULE_PROVENANCE_RECORDS.values()), 2)
        for ident in RIGGER_RULE_PROVENANCE_RECORDS:
            self.assertTrue(record_edition_matches(self.source, self.record(ident)))

    def test_missing_or_wrong_nested_identity(self):
        for ident in RIGGER_RULE_PROVENANCE_RECORDS:
            for key in self.record(ident)['data']['provenance']:
                for remove in (True, False):
                    record = self.record(ident)
                    if remove:
                        del record['data']['provenance'][key]
                    else:
                        record['data']['provenance'][key] = 'wrong'
                    self.assertFalse(record_edition_matches(self.source, record))

    def test_exact_binding_and_page_types(self):
        for ident in RIGGER_RULE_PROVENANCE_RECORDS:
            record = self.record(ident)
            for key, wrong in (('source', 'source.r3'), ('id', 'unknown'),
                               ('printed_pages', 32), ('pdf_pages', '1'),
                               ('edition_scope', 'SR2'), ('content_class', ['equipment_stat'])):
                self.assertFalse(record_edition_matches(self.source, {**record, key: wrong}))

    def test_conflicting_identity_aliases(self):
        for ident in RIGGER_RULE_PROVENANCE_RECORDS:
            for key in ('source_sha256', 'publication', 'catalog', 'edition', 'publisher', 'source_pdf_sha256'):
                record = self.record(ident)
                record['data'][key] = 'wrong'
                self.assertFalse(record_edition_matches(self.source, record))

    def test_source_hash_and_identity(self):
        for ident in RIGGER_RULE_PROVENANCE_RECORDS:
            for key in ('id', 'catalog', 'publisher', 'manifest', 'edition', 'sha256', 'physical_pages'):
                self.assertFalse(_rule_provenance_edition_matches({**self.source, key: 'wrong'}, self.record(ident)))
            self.assertFalse(record_edition_matches({**self.source, 'physical_pages': 210.0}, self.record(ident)))

    def test_unnumbered_artwork_range_stays_blocked(self):
        record = self.record(next(iter(RIGGER_RULE_PROVENANCE_RECORDS)))
        record.update(id='rule.rigging.r3-revised-special-sensor-qualifications-p30-32',
                      printed_pages='30-32', pdf_pages='32-34')
        self.assertFalse(record_edition_matches(self.source, record))
