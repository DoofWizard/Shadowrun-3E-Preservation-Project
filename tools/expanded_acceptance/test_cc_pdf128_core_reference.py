"""Synthetic regression for two CC physical-only routes, not source evidence."""
import copy
import unittest
import cc_pdf128_core_reference as cc


class OrdinaryWorksheetRouteTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(cc.SOURCE)
        self.page = {'pdf':128,'printed':None,'unnumbered_label':cc.LABEL,
                     'heading':'WEAPON RECORD SHEET','disposition':'mechanical',
                     'image_review':'synthetic fixture'}
        self.heading = 'Ranged Attack Target Numbers / Standard ordinary lookup'
        key,value = cc.ROUTES[self.heading]
        self.field = {'heading':self.heading,'class':'rule_exact','kind':'row',
                      'lineage':'sr3_effective','value':copy.deepcopy(value)}
        self.binding = {'mode':'sr3-accepted-core-equivalence/v1','path':cc.PATH,
                        'pointer':'/data/'+key,'core_obligation':'obligation.'+cc.RECORD+'.'+key}
        self.actual = copy.deepcopy(value)
        self.comparison = {'relation':cc.RELATION,'source_printed':None,
                           'worksheet_reference_only':True,'ordinary_nonparenthesized_only':True,
                           'alternate_values_and_footnotes_separately_required':True,
                           'preserve_core_conditions_without_weakening':True,
                           'rule_scope':'core_procedure_controls','conditions':'core_conditions_preserved',
                           'exceptions':'core_exceptions_preserved','units':'identical','optional_status':'core_status_preserved'}

    def run_it(self):
        return cc.core_value_matches(self.source,self.page,self.field,self.binding,cc.RECORD,
                                     self.binding['pointer'],self.actual,self.comparison)

    def test_ordinary(self): self.assertTrue(self.run_it())

    def test_categories(self):
        self.field['heading']='Ranged Attack Target Numbers / ordinary column categories'
        key,value=cc.ROUTES[self.field['heading']]
        self.field['value']=copy.deepcopy(value);self.actual=copy.deepcopy(value)
        self.binding.update(pointer='/data/'+key,core_obligation='obligation.'+cc.RECORD+'.'+key)
        self.assertTrue(self.run_it())

    def test_exact_source(self):
        for k,v in [('sha256','0'*64),('edition','SR2'),('physical_pages',130.0),('catalog','other')]:
            with self.subTest(k=k):
                self.source[k]=v;self.assertFalse(self.run_it());self.source=dict(cc.SOURCE)

    def test_exact_folio(self):
        self.page['printed']=127;self.assertFalse(self.run_it())
        self.page['printed']=None;self.page['pdf']=129;self.assertFalse(self.run_it())

    def test_parenthesized_not_equivalent(self):
        self.field['value']['Long']=8;self.actual['Long']=8;self.assertFalse(self.run_it())

    def test_strict_numeric_type(self):
        self.field['value']['Short']=4.0;self.actual['Short']=4.0;self.assertFalse(self.run_it())

    def test_not_full_table(self):
        self.field['heading']='Ranged Attack Target Numbers / complete worksheet';self.assertFalse(self.run_it())

    def test_require_all_qualifications(self):
        for k in list(self.comparison):
            with self.subTest(k=k):
                saved=self.comparison.pop(k);self.assertFalse(self.run_it());self.comparison[k]=saved

    def test_no_alternate_waiver(self):
        self.comparison['alternate_values_and_footnotes_separately_required']=False;self.assertFalse(self.run_it())

    def test_wrong_obligation(self):
        self.binding['core_obligation']='obligation.other';self.assertFalse(self.run_it())

    def test_wrong_pointer(self):
        self.binding['pointer']='/data/imaging_effect';self.assertFalse(self.run_it())

    def test_no_scope_extension(self):
        self.comparison['ordinary_nonparenthesized_only']=False;self.assertFalse(self.run_it())


if __name__=='__main__': unittest.main()
