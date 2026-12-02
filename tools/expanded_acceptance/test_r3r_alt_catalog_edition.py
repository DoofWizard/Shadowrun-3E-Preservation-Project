"""Exact historical catalog publication identities, not receipt acceptance."""
import copy
import unittest

from source_edition import (
    RIGGER_REVISED, RIGGER_CATALOG_SHA, RIGGER_LABEL, RIGGER_ALT_CATALOG_RECORDS,
    RIGGER_CATALOG_SCOPE, _alternate_catalog_edition_matches, record_edition_matches,
)


class AlternateCatalogEditionTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(zip(('id', 'catalog', 'publisher', 'manifest'), RIGGER_REVISED))
        self.source.update(edition='SR3', sha256=RIGGER_CATALOG_SHA, physical_pages=210)
        self.pub = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                    'catalog': 'FanPro10662', 'edition': RIGGER_LABEL}

    def record(self, ident):
        scope, printed, pdf, layout = RIGGER_ALT_CATALOG_RECORDS[ident]
        if layout == 'publication_and_hash':
            data = {'publication': copy.deepcopy(self.pub), 'source_sha256': RIGGER_CATALOG_SHA}
        else:
            p = copy.deepcopy(self.pub)
            p['publication'] = p.pop('title')
            p['source_pdf_sha256'] = RIGGER_CATALOG_SHA
            data = {'provenance': p}
        return dict(id=ident, source=self.source['id'], edition_scope=scope,
                    printed_pages=printed, pdf_pages=pdf, content_class=['equipment_stat'],
                    data=data)

    def test_exact_supported_record_inventory(self):
        self.assertEqual(set(RIGGER_ALT_CATALOG_RECORDS), {
            'equipment.vehicles.r3-revised-crawler-qualifications-p172-175',
            'equipment.vehicles.r3-revised-blimp-skimmer-trailer-qualifications-p175',
            'equipment.vehicles.r3-revised-autogyro-catalog-load-p184',
            'equipment.vehicles.r3-revised-uav-walker-table-qualifications-p177-178',
            'equipment.vehicles.r3-revised-hsct-efa-field-qualifications-p179-180',
            'equipment.vehicles.r3-revised-rotorcraft-market-qualifications-p183-184',
        })

    def test_exact_catalog_layouts(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            with self.subTest(ident=ident):
                self.assertTrue(record_edition_matches(self.source, self.record(ident)))

    def test_record_binding_mutations(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            record = self.record(ident)
            for key, wrong in (('id', 'unknown'), ('source', 'source.r3'),
                               ('edition_scope', 'SR2'), ('printed_pages', '1'),
                               ('pdf_pages', '2'), ('content_class', ['rule_exact'])):
                with self.subTest(ident=ident, key=key):
                    self.assertFalse(record_edition_matches(self.source, {**record, key: wrong}))

    def test_missing_or_conflicting_publication_fields(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            record = self.record(ident)
            key = 'publication' if 'publication' in record['data'] else 'provenance'
            for field in record['data'][key]:
                for mutation in ('remove', 'replace'):
                    r = copy.deepcopy(record)
                    if mutation == 'remove':
                        del r['data'][key][field]
                    else:
                        r['data'][key][field] = 'wrong'
                    with self.subTest(ident=ident, field=field, mutation=mutation):
                        self.assertFalse(record_edition_matches(self.source, r))

    def test_wrong_split_hash(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            r = self.record(ident)
            if 'source_sha256' not in r['data']:
                continue
            r['data']['source_sha256'] = '0' * 64
            self.assertFalse(record_edition_matches(self.source, r))
            del r['data']['source_sha256']
            self.assertFalse(record_edition_matches(self.source, r))

    def test_conflicting_or_mixed_aliases(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            for key in ('source_pdf_sha256', 'catalog_number', 'edition', 'original_pdf_sha256'):
                r = self.record(ident)
                r['data'][key] = 'wrong'
                self.assertFalse(record_edition_matches(self.source, r))
            r = self.record(ident)
            alternate = 'provenance' if 'publication' in r['data'] else 'publication'
            r['data'][alternate] = {}
            self.assertFalse(record_edition_matches(self.source, r))

    def test_exact_source_identity_and_types(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            r = self.record(ident)
            for key in ('id', 'catalog', 'publisher', 'manifest', 'edition', 'sha256', 'physical_pages'):
                with self.subTest(ident=ident, key=key):
                    self.assertFalse(_alternate_catalog_edition_matches({**self.source, key: 'wrong'}, r))
            self.assertFalse(record_edition_matches({**self.source, 'physical_pages': 210.0}, r))

    def test_unknown_id_no_new_alias(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            r = self.record(ident)
            r['id'] = 'unknown'
            self.assertFalse(record_edition_matches(self.source, r))

    def test_other_scope_does_not_gain_legacy_metadata_exception(self):
        for ident in RIGGER_ALT_CATALOG_RECORDS:
            r = self.record(ident)
            r['edition_scope'] = RIGGER_CATALOG_SCOPE + ' / SR2'
            self.assertFalse(record_edition_matches(self.source, r))
