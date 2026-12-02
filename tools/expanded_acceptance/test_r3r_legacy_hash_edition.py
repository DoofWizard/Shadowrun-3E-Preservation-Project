"""Only exact legacy source identities; no receipt or field acceptance."""
import unittest
from copy import deepcopy
from source_edition import (RIGGER_REVISED, RIGGER_CATALOG_SHA,
                            RIGGER_LEGACY_HASH_RECORDS, record_edition_matches)


class LegacyHashEditionTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(zip(('id', 'catalog', 'publisher', 'manifest'), RIGGER_REVISED))
        self.source.update(edition='SR3', sha256=RIGGER_CATALOG_SHA, physical_pages=210)

    def record(self, ident):
        printed, pdf, cls, layout = RIGGER_LEGACY_HASH_RECORDS[ident]
        prov = dict(publication='Rigger 3 Revised', publisher='FanPro',
                    catalog_number='FanPro10662', source_sha256=RIGGER_CATALOG_SHA)
        if layout == 'historical_provenance':
            prov.update(historical_comparison='FASA7910 Rigger 3, printed/PDF134–135',
                        historical_sha256='0857d118371309c73e5393caa0849a94ec11e1c0009c2eda8fa56169e515e860')
        return dict(id=ident, source=self.source['id'],
                    edition_scope='FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
                    printed_pages=printed, pdf_pages=pdf, content_class=[cls],
                    data={'source_pdf_sha256': RIGGER_CATALOG_SHA} if layout == 'direct_hash' else {'provenance': prov})

    def test_exact_inventory(self):
        self.assertEqual(len(RIGGER_LEGACY_HASH_RECORDS), 11)
        for ident in RIGGER_LEGACY_HASH_RECORDS:
            self.assertTrue(record_edition_matches(self.source, self.record(ident)), ident)

    def test_wrong_record_metadata(self):
        for ident in RIGGER_LEGACY_HASH_RECORDS:
            for key, bad in [('source', 'source.r3'), ('id', 'unknown'), ('edition_scope', 'SR2'),
                             ('printed_pages', '1'), ('pdf_pages', '2'), ('content_class', ['campaign_guidance'])]:
                self.assertFalse(record_edition_matches(self.source, {**self.record(ident), key: bad}))

    def test_wrong_source(self):
        for ident in RIGGER_LEGACY_HASH_RECORDS:
            for key, bad in [('edition', 'SR2'), ('sha256', 'wrong'), ('physical_pages', 210.0)]:
                self.assertFalse(record_edition_matches({**self.source, key: bad}, self.record(ident)))

    def test_missing_or_conflicting_identity(self):
        for ident in RIGGER_LEGACY_HASH_RECORDS:
            r = self.record(ident)
            d = r['data'].get('provenance', r['data'])
            for key in list(d):
                for remove in (True, False):
                    bad = deepcopy(r)
                    target = bad['data'].get('provenance', bad['data'])
                    if remove:
                        del target[key]
                    else:
                        target[key] = 'wrong'
                    self.assertFalse(record_edition_matches(self.source, bad))
            for key in ('publisher', 'edition', 'publication', 'catalog_number', 'source_sha256'):
                bad = deepcopy(r)
                bad['data'][key] = 'wrong'
                self.assertFalse(record_edition_matches(self.source, bad))

    def test_unlisted_record_with_matching_hash_stays_blocked(self):
        r = self.record(next(iter(RIGGER_LEGACY_HASH_RECORDS)))
        r['id'] = 'rule.unlisted'
        self.assertFalse(record_edition_matches(self.source, r))
