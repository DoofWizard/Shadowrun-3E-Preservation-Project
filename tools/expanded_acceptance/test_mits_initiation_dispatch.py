"""Synthetic dispatch tests only; no original source or custody claims."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import validator
from blocker_triage import scan
from mits_initiation_staged_receipt import IDENTITY, LAYOUT, PATH, RID, bind, scope, verify_attestation
from test_validator import FixtureGit, art


class InitiationDispatchTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(IDENTITY)
        self.record = dict(id=RID, source=IDENTITY['id'], edition_scope='SR3',
                           printed_pages='58', pdf_pages='59', content_class=['rule_exact'],
                           data={'choices_per_grade': 1})
        self.field = dict(id='f', heading='Fixture', kind='rule', lineage='sr3_effective',
                          value=1, **{'class': 'rule_exact'})
        pages = [dict(pdf=i, printed=None, image_review='synthetic', heading='Fixture',
                      disposition='zero_rules', reason='synthetic', fields=[])
                 for i in range(1, 179)]
        pages[58].update(printed=58, disposition='mechanical', fields=[self.field])
        self.review = dict(protocol=validator.PROTOCOL, reviewer='Inventory', source=self.source,
                           pages=pages, expected_printed_folios=[58], unrepresented_printed=[],
                           unresolved_fields=[], contradictions=[])
        self.bindings = {'f': dict(path=PATH, pointer='/data/choices_per_grade')}
        self.tx = dict(layout=LAYOUT, prewrite_archive=art(b'pre'), confirmed_archive=art(b'post'))
        self.evidence = dict(protocol=validator.PROTOCOL, custodian='Custodian', transactions={PATH:self.tx})
        self.git = FixtureGit()
        self.git.files[self.git.head, self.source['manifest']] = validator.encoded(dict(
            id=self.source['id'], source_pdf_sha256=self.source['sha256'], edition='SR3',
            catalog_number='FASA7907', publisher='FASA Corporation'))
        self.history = {'path': PATH, 'semantic_commit':'a'*40}
        self.att = dict(protocol='sr3-mits-initiation-staged-review/v1', source=self.source['id'],
                        source_sha256=self.source['sha256'], edition='SR3', catalog='FASA7907',
                        publisher='FASA Corporation', history=self.history, reviewer='Witness',
                        original_review_locator='synthetic', baseline_reviewed_independently=True,
                        candidate_reviewed_independently=True, nested_text_reviewed=True,
                        all_changed_fields_reviewed=True, historical_custody_and_chronology_reviewed=True,
                        legacy_predecessor_scope_reviewed=True, legacy_predecessor_not_certified=True,
                        detailed_procedure_equivalence_reviewed=True, same_edition_confirmed=True,
                        current_controls=True)
        self.diagnostic = dict(status='BLOCKED', history=self.history, transition={'fixture': True},
                               legacy_predecessor_accepted=False, formal_acceptance=False)

    def assess(self):
        return validator.assess(self.git,self.review,self.bindings,self.evidence,self.source['sha256'],178)

    def codes(self):
        return {b['code'] for b in scan(self.review,self.bindings,self.evidence)['blockers']}

    def test_exact_scope(self):
        self.assertTrue(scope(self.source,PATH))
        for key in self.source:
            self.assertFalse(scope(dict(self.source, **{key:None}),PATH))
        self.assertFalse(scope(self.source,'rules/magic/other.yml'))

    def test_real_dispatch_requires_independent_attestation(self):
        with self.assertRaisesRegex(ValueError,'mits_initiation_independent_custody'):
            self.assess()

    def test_triage_recognizes_layout_but_requires_attestation(self):
        self.assertIn('mits_initiation_missing_independent_attestation',self.codes())
        self.assertNotIn('unsupported_historical_archive_layout',self.codes())
        self.tx['independent_attestation'] = art(b'synthetic')
        self.assertEqual(self.codes(),set())
        self.assertFalse(scan(self.review,self.bindings,self.evidence)['formal_acceptance'])

    def test_triage_tampered_or_missing_archives(self):
        self.tx['prewrite_archive']['sha256'] = '0'*64
        self.tx['confirmed_archive']['bytes_base64'] = '!!!'
        self.assertIn('mits_initiation_artifact_pin_mismatch:prewrite_archive',self.codes())
        self.assertIn('mits_initiation_invalid_artifact_bytes:confirmed_archive',self.codes())
        del self.tx['prewrite_archive']
        self.assertIn('mits_initiation_missing_prewrite_archive',self.codes())

    def test_wrong_source_cannot_dispatch(self):
        self.source['catalog']='OTHER'
        self.assertIn('mits_initiation_layout_or_source_mismatch',self.codes())
        with self.assertRaisesRegex(ValueError,'layout_or_source_mismatch'):
            bind(None,self.source,PATH,self.tx,'Inventory','Custodian',None)

    def test_attestation_rejects_each_missing_requirement_and_identity_overlap(self):
        verify_attestation(self.att,self.history,'Inventory','Custodian')
        for key in self.att:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_attestation({k:v for k,v in self.att.items() if k!=key},self.history,'Inventory','Custodian')
        for who in (' inventory ', 'CUSTODIAN', ''):
            with self.assertRaises(ValueError):
                verify_attestation(dict(self.att,reviewer=who),self.history,'Inventory','Custodian')
        with self.assertRaises(ValueError):
            verify_attestation(self.att,self.history,'Custodian',' custodian ')

    def test_assess_binds_only_exact_typed_original_field(self):
        self.tx['independent_attestation'] = art(json.dumps(self.att).encode())
        with patch('mits_initiation_staged_receipt.verify_history',return_value=(self.record,dict(self.diagnostic))):
            r=self.assess()
            self.assertEqual(r['archive_diagnostics'][PATH]['status'],'consistent_independently_bound_initiation_history')
            self.assertFalse(r['archive_diagnostics'][PATH]['legacy_predecessor_accepted'])
            self.assertFalse(r['formal_acceptance'])
            self.field['value']=True
            with self.assertRaisesRegex(ValueError,'typed_field_mismatch'):
                self.assess()
            self.field['value']=1
            self.tx['independent_attestation']=art(b'{}')
            with self.assertRaisesRegex(ValueError,'independent_custody'):
                self.assess()

    def test_cli_requires_successful_bound_diagnostic_and_does_not_repeat_gates(self):
        import fitz
        with tempfile.TemporaryDirectory() as d:
            pdf=Path(d)/'synthetic.pdf'
            doc=fitz.open(); doc.new_page(); doc.save(pdf); doc.close()
            self.git.read=lambda *args: validator.encoded(self.record)
            args=['validator']
            for k in ('repo','head','pdf','review','review-sha','bindings','bindings-sha','evidence','evidence-sha'):
                args.extend(['--'+k,str(pdf) if k=='pdf' else 'fixture'])
            for status in ('BLOCKED','consistent_independently_bound_initiation_history'):
                result=dict(records_checked=1,archive_diagnostics={PATH:dict(self.diagnostic,status=status)})
                verified=json.dumps(dict(status='source_pdf_hash_verified',source=self.source['id'],sha256=validator.sha(pdf.read_bytes()))).encode()
                with patch('sys.argv',args), patch('validator.Git',return_value=self.git), \
                     patch('validator.pinned',side_effect=[self.review,self.bindings,self.evidence]), \
                     patch('validator.assess',return_value=result), patch('validator.subprocess.check_output',return_value=verified) as call, \
                     contextlib.redirect_stdout(io.StringIO()) as out:
                    code=validator.main()
                self.assertEqual(call.call_count,1)
                if status=='BLOCKED':
                    self.assertEqual(code,1)
                    self.assertIn('mits_initiation_independent_binding_required',out.getvalue())
                else:
                    self.assertEqual(code,0)
                    self.assertEqual(json.loads(out.getvalue())['index_registration_transitions'][PATH],{'fixture':True})


if __name__=='__main__': unittest.main()
