"""Synthetic focused tests of the exact retained printed Optempo variant."""
import copy
import unittest
from validator import (R3R_SHEET_SOURCE, R3R_SHEET_PATH, R3R_OPTEMPO_PRINTED,
                       r3r_optempo_printed_binding, r3r_optempo_variant_pair)
import test_r3r_unnumbered_sheet as fixture_module


class PrintedOptempoTests(unittest.TestCase):
    def setUp(self):
        fixture = fixture_module.UnnumberedSheetTests(); fixture.setUp()
        self.s, self.r = fixture.source, fixture.record
        self.r['data']['compared_original_rule'] = copy.deepcopy(R3R_OPTEMPO_PRINTED)
        self.p = dict(pdf=77, printed=75, disposition='mechanical', image_review='synthetic')
        self.f = dict(id='printed', heading='Calculating Optempo Rates', kind='row',
                      lineage='preserved_variant', **{'class': 'rule_exact'},
                      value=copy.deepcopy(R3R_OPTEMPO_PRINTED))
        self.b = dict(path=R3R_SHEET_PATH, pointer='/data/compared_original_rule')
        self.of = dict(fixture.field, id='sheet', heading='Optempo Cost',
                       value={'numerator': 'Maintenance Cost', 'divisor': 100000})
        self.op = fixture.page
        self.ob = dict(path=R3R_SHEET_PATH, pointer='/data/original_sheet/optempo_cost_formula')
        self.fields = {'printed': (self.f, self.p), 'sheet': (self.of, self.op)}
        self.bindings = {'printed': self.b, 'sheet': self.ob}
        self.conflicts = [dict(fields=['printed','sheet'], disposition='preserve_distinct_variants', reason='synthetic')]

    def match(self):
        return r3r_optempo_printed_binding(self.s, self.p, self.b, self.f, self.r)

    def pair(self):
        return r3r_optempo_variant_pair(self.s, self.fields, self.bindings, self.conflicts, 'printed')

    def test_exact_binding_and_pair(self):
        self.assertTrue(self.match()); self.assertTrue(self.pair())

    def test_false_folio_and_review(self):
        for k,v in [('printed',76), ('pdf',78), ('pdf','77'), ('image_review',''), ('disposition','zero_rules')]:
            p = dict(self.p, **{k:v})
            self.assertFalse(r3r_optempo_printed_binding(self.s,p,self.b,self.f,self.r))

    def test_wrong_pointer_or_record(self):
        for b in [dict(self.b,pointer='/data/original_sheet'),dict(self.b,path='rules/other.yml'),dict(self.b,mode='external')]:
            self.assertFalse(r3r_optempo_printed_binding(self.s,self.p,b,self.f,self.r))
        self.r['data']['compared_original_rule']['physical_pdf_page']=78
        self.assertFalse(self.match())

    def test_type_and_preserved_variant(self):
        self.f['value']['divisor']=100000.0
        self.assertFalse(self.match())
        self.f['value']['divisor']=100000
        self.f['lineage']='sr3_effective'
        self.assertFalse(self.match())

    def test_wrong_counterpart_or_unpaired_conflict(self):
        self.conflicts=[]; self.assertFalse(self.pair())
        self.conflicts=[dict(fields=['printed','sheet','unrelated'],disposition='preserve_distinct_variants',reason='synthetic')]
        self.assertFalse(self.pair())
        self.conflicts=[dict(fields=['printed','sheet'],disposition='preserve_distinct_variants',reason='synthetic')]
        self.of['value']['numerator']='Total Cost'; self.assertFalse(self.pair())

    def test_no_inferred_source_or_collapsed_variant(self):
        self.s['sha256']='wrong';self.assertFalse(self.match());self.assertFalse(self.pair())


if __name__=='__main__': unittest.main()
