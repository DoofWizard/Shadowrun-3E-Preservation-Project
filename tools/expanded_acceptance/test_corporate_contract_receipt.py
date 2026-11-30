"""Synthetic regression checks for the FASA7125 contract archive backend."""
import copy
import unittest
from corporate_contract_receipt import (KEY, LAYOUT, PATH, RECORD, SID, SHA, SOURCE_IDENTITY,
                                        transition, attest, bind, verify)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.before = {'id': SID, 'other': {'unchanged': True}}
        self.entry = {'record': RECORD, 'path': PATH, 'confirmation': 'verified'}
        self.after = {**self.before, KEY: self.entry}
        self.diagnostic = {'semantic_commit': 'a'*40, 'semantic_blob': 'b'*40,
                           'index_commit': 'c'*40, 'index_blob': 'd'*40,
                           'index_pointer': '/'+KEY, 'prewrite_sha256': 'a'*64}
        self.attestation = {'protocol': 'sr3-cd-contract-review/v1', 'source': SID,
                            'source_sha256': SHA, 'edition': 'SR3', 'catalog': 'FASA7125',
                            'publisher': 'FASA', 'path': PATH, 'record_id': RECORD,
                            'printed_pages': '56-57', 'pdf_pages': '62-63',
                            'conflict_reference': {'printed': 129, 'pdf': 135},
                            'transaction': self.diagnostic.copy(),
                            'baseline_reviewed_independently': True,
                            'candidate_reviewed_independently': True, 'nested_text_reviewed': True,
                            'historical_custody_and_chronology_reviewed': True,
                            'all_changed_fields_reviewed': True, 'distinct_source_variants_preserved': True,
                            'reviewer': 'separate reviewer', 'original_review_locator': 'synthetic only'}

    def test_append(self):
        transition(self.before, self.after, self.after)

    def test_preexisting(self):
        with self.assertRaises(ValueError):
            transition(self.after, self.after, self.after)

    def test_unrelated_change(self):
        with self.assertRaises(ValueError):
            transition(self.before, {**self.after,'other':False}, self.after)

    def test_hidden_duplicate(self):
        for name in ('record', 'id', 'record_id'):
            with self.assertRaises(ValueError):
                transition(self.before,self.after,{**self.after,'extra':[{name:RECORD}]})

    def test_stale_live(self):
        live = copy.deepcopy(self.after)
        live[KEY]['confirmation'] = 'pending'
        with self.assertRaises(ValueError):
            transition(self.before,self.after,live)

    def test_attestation(self):
        attest(self.attestation,self.diagnostic,'inventory','custodian')

    def test_attestation_rejections(self):
        for edit in ({'reviewer':'inventory'}, {'reviewer':'custodian'}, {'transaction':{}},
                     {'historical_custody_and_chronology_reviewed':False}, {'edition':'SR2'},
                     {'distinct_source_variants_preserved':1}, {'conflict_reference':{'printed':129,'pdf':129}},
                     {'original_review_locator':''}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                attest({**self.attestation,**edit},self.diagnostic,'inventory','custodian')

    def test_missing_attestation(self):
        with self.assertRaisesRegex(ValueError,'independent_custody'):
            bind(None,SOURCE_IDENTITY,PATH,{'layout':LAYOUT},'inventory','custodian',None,None)

    def test_wrong_source(self):
        with self.assertRaisesRegex(ValueError,'source_identity'):
            verify(None,{**SOURCE_IDENTITY,'edition':'SR2'},{'layout':LAYOUT},None,None)


if __name__ == '__main__':
    unittest.main()
