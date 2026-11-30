"""Synthetic tests only: worksheet inventory and source-pinned binding."""
import copy
import json
import unittest
from r3r_vehicle_sheet import (SOURCE, LABEL, GROUPS, MODIFIERS, CORE_ROWS, PATH,
                               RECORD, POINTER, OBLIGATION, RELATION, inventory, core_value_matches)
from core_equivalence import CORE_MANIFEST, CORE_QUEUE, CORE_RECEIPT, git_blob, verify, Blocked
import test_core_equivalence as fixtures
from blocker_triage import scan


class VehicleSheetTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(SOURCE)
        self.page = {'pdf': 208, 'printed': None, 'heading': 'Vehicle Record Sheet',
                     'unnumbered_label': LABEL, 'disposition': 'mechanical', 'image_review': 'fixture',
                     'fields': [{'id': str(i), 'heading': h, 'class': 'rule_exact', 'kind': 'row',
                                 'lineage': 'preserved_variant' if h == 'Optempo Cost' else 'sr3_effective',
                                 'value': copy.deepcopy(v)} for i, (h,v) in enumerate(GROUPS.items())]}
        self.field = self.page['fields'][3]
        self.binding = {'mode': 'sr3-accepted-core-equivalence/v1', 'path': PATH,
                        'pointer': POINTER, 'core_obligation': OBLIGATION}
        self.comparison = {'relation': RELATION, 'source_printed': None, 'worksheet_reference_only': True,
                           'preserve_core_conditions_without_weakening': True,
                           'light_speed_reduction_worksheet_literal': 'NA', 'light_speed_reduction_core_percent': 0,
                           'normalized_worksheet_value': copy.deepcopy(MODIFIERS), 'rule_scope': 'core_procedure_controls',
                           'conditions': 'core_conditions_preserved', 'exceptions': 'core_exceptions_preserved',
                           'units': 'identical', 'optional_status': 'core_status_preserved'}

    def test_complete_and_split_inventory(self):
        self.assertTrue(inventory(self.source, self.page))
        f = self.page['fields'].pop(1)
        self.page['fields'] += [dict(f, id='operand', value='Maintenance Cost'), dict(f, id='divisor', value=100000)]
        self.assertTrue(inventory(self.source, self.page))

    def test_missing_each_group(self):
        for i in range(5):
            page = copy.deepcopy(self.page); page['fields'].pop(i)
            self.assertFalse(inventory(self.source, page))

    def test_wrong_literal_and_type(self):
        self.field['value'][0]['speed_rating_reduction_percent'] = 0
        self.assertFalse(inventory(self.source, self.page))
        self.field['value'][0]['speed_rating_reduction_percent'] = 'NA'
        self.field['value'][1]['speed_rating_reduction_percent'] = 25.0
        self.assertFalse(inventory(self.source, self.page))

    def test_wrong_folio_source_duplicate_or_lineage(self):
        for k,v in [('printed',206),('pdf',209),('pdf','208'),('image_review',''),('disposition','zero_rules')]:
            self.assertFalse(inventory(self.source, dict(self.page, **{k:v})))
        self.assertFalse(inventory(dict(self.source, sha256='wrong'), self.page))
        self.assertFalse(inventory(self.source, dict(self.page, fields=self.page['fields']+[self.field])))
        self.page['fields'][1]['lineage'] = 'sr3_effective'
        self.assertFalse(inventory(self.source, self.page))

    def test_exact_reference_and_condition_rejections(self):
        def match(c, actual=CORE_ROWS, binding=None):
            return core_value_matches(self.source, self.page, self.field, binding or self.binding,
                                      RECORD, POINTER, actual, c)
        self.assertTrue(match(self.comparison))
        for k,v in [('light_speed_reduction_worksheet_literal',0),('light_speed_reduction_core_percent',False),
                    ('conditions','identical'),('worksheet_reference_only',False),('source_printed',206)]:
            self.assertFalse(match(dict(self.comparison, **{k:v})))
        self.assertFalse(match(self.comparison, actual=MODIFIERS))
        self.assertFalse(match(self.comparison, binding=dict(self.binding, pointer='/data/crash_test')))

    def test_triage_reports_omitted_groups(self):
        self.page['fields'] = [self.field]
        review = {'protocol':'sr3-expanded-acceptance/v1','source':self.source,'reviewer':'fixture R',
                  'pages':[self.page],'expected_printed_folios':[],'unrepresented_printed':[],
                  'contradictions':[],'unresolved_fields':[]}
        e = {'protocol':'sr3-expanded-acceptance/v1','custodian':'fixture C','transactions':{}}
        codes = {b['code'] for b in scan(review,{self.field['id']:self.binding},e)['blockers']}
        self.assertIn('r3r_vehicle_sheet_complete_inventory_required', codes)
        self.assertIn('independent_original_page_comparison_missing', codes)

    def test_full_core_adapter_keeps_immutable_receipt_and_independence(self):
        f = fixtures.CoreEquivalenceTests(); f.setUp()
        f.record.update(id=RECORD, data={'damage_modifiers':copy.deepcopy(CORE_ROWS)})
        raw = fixtures.dump(f.record)
        f.git.bytes[(f.commit,PATH)] = raw; f.git.bytes[(f.git.head,PATH)] = raw
        f.manifest['postscan_verified_mechanics_recovery']['verified_semantic_records'] = [
            {'id':RECORD,'path':PATH,'blob':git_blob(raw),'gate':'verified'}]
        f.queue['core_acceptance_inventory']['bindings'] = {OBLIGATION:{'record_id':RECORD,'record_pointer':POINTER}}
        mr,qr = fixtures.dump(f.manifest),fixtures.dump(f.queue)
        f.git.bytes[(f.commit,CORE_MANIFEST)] = mr; f.git.bytes[(f.commit,CORE_QUEUE)] = qr
        f.receipt['assessment'].update(manifest_blob=git_blob(mr),closure_queue_blob=git_blob(qr))
        rr = json.dumps(f.receipt).encode(); f.git.bytes[(f.commit,CORE_RECEIPT)] = rr
        f.proof['receipt_blob'] = git_blob(rr)
        c = self.comparison
        c.update(source_field_id=self.field['id'],core_obligation=OBLIGATION,source_id=self.source['id'],
                 source_sha256=self.source['sha256'],core_source_sha256=f.proof['original_pdf_sha256'],
                 source_pdf=208,original_heading=self.field['heading'],lineage='sr3_effective',
                 reviewer='fixture third',source_image_review='fixture worksheet',core_image_review='fixture core')
        f.proof['comparisons'] = {self.field['id']:c}
        args = (f.git,self.source,self.field,self.page,self.binding,f.proof,'fixture R','fixture C')
        result = verify(*args)
        self.assertEqual(result['status'],'CORE_VEHICLE_SHEET_REFERENCE_CANDIDATE')
        self.assertFalse(result['formal_acceptance'])
        c['reviewer'] = 'fixture C'
        with self.assertRaises(Blocked): verify(*args)
        c['reviewer'] = 'fixture third'; f.git.bytes[(f.git.head,PATH)] += b'\n'
        with self.assertRaises(Blocked): verify(*args)


if __name__ == '__main__': unittest.main()
