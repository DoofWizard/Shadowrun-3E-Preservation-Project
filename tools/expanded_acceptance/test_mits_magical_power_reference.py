"""Synthetic adversarial tests, not production source/custody evidence."""
import copy
import unittest
from mits_magical_power_reference import (SOURCE, PATH, POINTER, RECORD_ID, BLOB, PROTOCOL,
                                          comparison_matches, record_matches)


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(SOURCE)
        table = dict(id='table', heading='Physical Adept Powers Table', kind='row',
                     lineage='sr3_effective', value=1, **{'class': 'rule_exact'})
        target = dict(table, id='target', heading='Magical Power', kind='rule')
        self.fields = {'table': (table, dict(printed=164, pdf=165, disposition='mechanical', image_review='fixture:165')),
                       'target': (target, dict(printed=22, pdf=23, disposition='mechanical', image_review='fixture:23'))}
        self.bindings = {'table': dict(path=PATH, pointer=POINTER, same_source_reference='target'),
                         'target': dict(path=PATH, pointer=POINTER)}
        self.proof = dict(protocol=PROTOCOL, source_sha256=SOURCE['sha256'],
                          table_obligation='table', target_obligation='target', table_printed=164,
                          table_pdf=165, target_printed=22, target_pdf=23, row='Magical Power',
                          cost=1, cost_basis='per_level', record_id=RECORD_ID, record_blob=BLOB,
                          path=PATH, pointer=POINTER, table_image_review='fixture:165',
                          target_image_review='fixture:23', reviewer='R', custodian='C',
                          explicit_reference_reviewed=True, same_cost_and_units_reviewed=True,
                          no_distinct_table_mechanics=True)
        self.record = dict(id=RECORD_ID, source=SOURCE['id'], edition_scope='SR3',
                           content_class=['rule_exact'], printed_pages='22,24', pdf_pages='23,25',
                           data={'character_creation': {'magical_power_cost_per_level': 1}})

    def match(self):
        return comparison_matches(self.source, 'table', self.fields, self.bindings, self.proof, 'R', 'C')

    def test_positive(self):
        self.assertTrue(self.match())
        self.assertTrue(record_matches(self.record, BLOB))

    def test_wrong_source_or_edition(self):
        for k, v in [('sha256', '0'*64), ('edition', 'SR2'), ('physical_pages', 177), ('publisher', 'other')]:
            with self.subTest(k=k):
                self.source = dict(SOURCE, **{k: v})
                self.assertFalse(self.match())

    def test_wrong_table_or_target_location(self):
        for fid, key, val in [('table', 'printed', 165), ('table', 'pdf', '165'),
                              ('target', 'printed', 24), ('target', 'pdf', 25),
                              ('target', 'image_review', ''), ('table', 'disposition', 'zero_rules')]:
            with self.subTest(fid=fid, key=key, val=val):
                original = copy.deepcopy(self.fields)
                self.fields[fid][1][key] = val
                self.assertFalse(self.match())
                self.fields = original

    def test_missing_or_recursive_target(self):
        target = self.fields.pop('target')
        self.assertFalse(self.match())
        self.fields['target'] = target
        self.bindings['target']['same_source_reference'] = 'table'
        self.assertFalse(self.match())

    def test_exact_typed_value_and_units(self):
        for val in (True, 1.0, '1', 2):
            self.fields['table'][0]['value'] = val
            self.assertFalse(self.match())
        self.fields['table'][0]['value'] = 1
        self.proof['cost_basis'] = 'flat'
        self.assertFalse(self.match())

    def test_wrong_path_pointer_class_lineage(self):
        self.bindings['target']['pointer'] = '/data/character_creation/spell_points_per_level'
        self.assertFalse(self.match())
        self.bindings['target']['pointer'] = POINTER
        self.fields['target'][0]['class'] = 'campaign_guidance'
        self.assertFalse(self.match())
        self.fields['target'][0]['class'] = 'rule_exact'
        self.fields['target'][0]['lineage'] = 'sr3_optional'
        self.assertFalse(self.match())

    def test_review_and_custody_required(self):
        for key, value in [('reviewer', 'C'), ('custodian', 'R'), ('explicit_reference_reviewed', False),
                           ('no_distinct_table_mechanics', False), ('same_cost_and_units_reviewed', 1)]:
            old = self.proof[key]
            self.proof[key] = value
            self.assertFalse(self.match())
            self.proof[key] = old
        self.assertFalse(comparison_matches(self.source, 'table', self.fields, self.bindings, self.proof, 'R', 'R'))
        self.proof = None
        self.assertFalse(self.match())

    def test_record_mismatch_rejected(self):
        self.assertFalse(record_matches(self.record, '0'*40))
        self.record['data']['character_creation']['magical_power_cost_per_level'] = True
        self.assertFalse(record_matches(self.record, BLOB))
        self.record['data']['character_creation']['magical_power_cost_per_level'] = 1
        self.record['printed_pages'] = '164'
        self.assertFalse(record_matches(self.record, BLOB))

    def test_extra_or_mismatched_evidence_rejected(self):
        self.proof['extra'] = 'unreviewed'
        self.assertFalse(self.match())
        del self.proof['extra']
        self.proof['target_obligation'] = 'table'
        self.assertFalse(self.match())


if __name__ == '__main__':
    unittest.main()
