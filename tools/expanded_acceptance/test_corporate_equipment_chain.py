"""Synthetic structural and dispatch tests; production archives remain private."""
import copy
import io
import unittest
import zipfile
from corporate_equipment_chain import (CHAIN, PATH, RECORD, LAYOUT, SID, SHA, SOURCE_IDENTITY,
                                       read_pair, registrations, transition, attest, verify_chain, bind_chain)


class EquipmentTests(unittest.TestCase):
    def setUp(self):
        self.entry = {'record': RECORD, 'path': PATH, 'confirmation': 'verified'}
        self.base = {'id': SID, 'other': True}
        self.first = {**self.base, CHAIN[0]: copy.deepcopy(self.entry)}
        self.live = {**self.first, CHAIN[1]: copy.deepcopy(self.entry)}
        self.history = [{'semantic_commit': 'a'*40}, {'semantic_commit': 'b'*40}]
        self.att = {'protocol':'sr3-cd-equipment-chain-review/v1','source':SID,'source_sha256':SHA,'edition':'SR3','catalog':'FASA7125','publisher':'FASA',
                    'path':PATH,'record_id':RECORD,'revisions':self.history,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,
                    'nested_text_reviewed':True,'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,
                    'original_edition_references_preserved':True,'current_source_local_version_controls':True,
                    'reviewer':'independent reviewer','original_review_locator':'synthetic only'}

    def test_both_transitions(self):
        transition(self.base,self.first,self.live,0)
        transition(self.first,self.live,self.live,1)

    def test_missing_predecessor(self):
        with self.assertRaises(ValueError):
            transition(self.base,{**self.base,CHAIN[1]:self.entry},self.live,1)

    def test_unrelated_change(self):
        with self.assertRaises(ValueError):
            transition(self.base,{**self.first,'other':False},self.live,0)

    def test_duplicate_or_alias(self):
        for extra in ({'record_id':RECORD}, {'record_path':PATH}, {'path':PATH}):
            with self.assertRaises(ValueError):
                registrations({**self.live,'extra':[extra]})
        with self.assertRaises(ValueError):
            registrations({**self.live,CHAIN[0]:{'id':RECORD,'path':PATH}})

    def test_changed_historic_registration(self):
        latest = copy.deepcopy(self.live); latest[CHAIN[0]]['confirmation'] = 'pending'
        with self.assertRaises(ValueError):
            transition(self.base,self.first,latest,0)

    def test_attestation(self):
        attest(self.att,self.history,'inventory','custodian')

    def test_attestation_rejects_bad_pins(self):
        for edit in ({'reviewer':'inventory'}, {'reviewer':'custodian'}, {'revisions':self.history[::-1]}, {'historical_custody_and_chronology_reviewed':1}, {'edition':'SR2'}, {'original_edition_references_preserved':False}, {'original_review_locator':''}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                attest({**self.att,**edit},self.history,'inventory','custodian')

    def test_archive_layouts(self):
        for pos in (0,1):
            p = 'journal/' if pos else 'journal-gear/'
            names = ['baseline.yml','candidate.yml','plan.json','source-review.json'] + (['input-manifest.yml'] if pos else [])
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:
                if pos: z.writestr(p,b'')
                for name in names: z.writestr(p+name,b'fixture')
            self.assertEqual(set(read_pair(buf.getvalue(),pos,False)),set(names))
            with self.assertRaises(ValueError): read_pair(buf.getvalue(),pos,True)
            with self.assertRaises(ValueError): read_pair(buf.getvalue(),1-pos,False)

    def test_bad_source_and_incomplete_chain(self):
        with self.assertRaisesRegex(ValueError,'source_identity'):
            verify_chain(None,{**SOURCE_IDENTITY,'edition':'SR2'},[],None,None)
        with self.assertRaisesRegex(ValueError,'two_original_revisions_required'):
            verify_chain(None,SOURCE_IDENTITY,[{}],None,None)

    def test_missing_custody(self):
        with self.assertRaisesRegex(ValueError,'independent_custody'):
            bind_chain(None,SOURCE_IDENTITY,PATH,{'layout':LAYOUT},'inventory','custodian',None,None)

    def test_triage(self):
        from blocker_triage import scan
        from test_blocker_triage import TriageTests
        f = TriageTests(); f.setUp(); f.review['source'] = SOURCE_IDENTITY.copy(); f.bindings['a']['path'] = PATH
        f.evidence['transactions'] = {PATH:{'layout':LAYOUT,'revisions':[]}}
        codes = {b['code'] for b in scan(f.review,f.bindings,f.evidence)['blockers']}
        self.assertIn('cd_equipment_two_original_revisions_required',codes)
        self.assertIn('cd_equipment_independent_custody_required',codes)
        self.assertNotIn('cd_equipment_layout_or_source_mismatch',codes)

    def test_validator_dispatch(self):
        from test_validator import AcceptanceTests
        from unittest.mock import patch
        f = AcceptanceTests(); f.setUp(); f.evidence['transactions'][f.path] = {'layout':LAYOUT}
        with patch('corporate_equipment_chain.bind_chain',side_effect=ValueError('cd_equipment_independent_custody_required')) as adapter:
            with self.assertRaisesRegex(ValueError,'cd_equipment_independent_custody_required'):
                f.run_assess()
            adapter.assert_called_once()


if __name__ == '__main__':
    unittest.main()
