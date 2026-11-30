"""Synthetic tests of the narrow historical binding; no custody claims."""
import copy
import unittest
from unittest.mock import patch
from mits_elemental_acceptance import (IDENTITY, PATHS, LIST, LAYOUT, SOURCE,
    SOURCE_SHA, append_only, bind, scope, verify_attestation)


class ElementalTests(unittest.TestCase):
    def setUp(self):
        self.path = 'entities/spirits/element-gnome.yml'
        self.history = {'path': self.path, 'semantic_commit': 'a'*40}
        self.att = dict(protocol='sr3-mits-elemental-compact-review/v1', source=SOURCE,
            source_sha256=SOURCE_SHA, edition='SR3', catalog='FASA7907',
            publisher='FASA Corporation', history=self.history,
            baseline_reviewed_independently=True, candidate_reviewed_independently=True,
            nested_text_reviewed=True, all_changed_fields_reviewed=True,
            historical_custody_and_chronology_reviewed=True, legacy_predecessor_scope_reviewed=True,
            legacy_predecessor_not_certified=True, same_edition_confirmed=True,
            current_controls=True, reviewer='Independent witness', original_review_locator='fixture')

    def test_exact_source_and_path(self):
        for path in PATHS:
            self.assertTrue(scope(IDENTITY, path))
        for key in IDENTITY:
            self.assertFalse(scope(dict(IDENTITY, **{key: None}), self.path))
        self.assertFalse(scope(IDENTITY, 'entities/spirits/other.yml'))

    def test_append_only(self):
        old = {LIST: [{'id':'a'}], 'other': True}
        new = {LIST: [{'id':'a'}, {'id':'b'}], 'other': True}
        append_only(old,new,'/'+LIST+'/1')
        for bad in ({**new,'other':1}, {**new,LIST:list(reversed(new[LIST]))},
                    {**new,LIST:new[LIST]+[{'id':'c'}]}):
            with self.assertRaises(ValueError): append_only(old,bad,'/'+LIST+'/1')
        with self.assertRaises(ValueError): append_only(old,new,'/'+LIST+'/0')

    def test_independent_attestation(self):
        verify_attestation(self.att, self.history, 'Inventory', 'Custodian')
        for k in self.att:
            bad = dict(self.att); del bad[k]
            with self.subTest(key=k), self.assertRaises(ValueError):
                verify_attestation(bad,self.history,'Inventory','Custodian')
        for who in (' Inventory ', 'custodian', ''):
            with self.assertRaises(ValueError):
                verify_attestation(dict(self.att,reviewer=who),self.history,'Inventory','Custodian')
        with self.assertRaises(ValueError):
            verify_attestation(self.att,dict(self.history,semantic_commit='b'*40),'Inventory','Custodian')

    def test_missing_custody_fails_before_git(self):
        with self.assertRaisesRegex(ValueError,'independent_custody'):
            bind(None, IDENTITY, self.path, {'layout':LAYOUT}, 'R', 'C', None)

    def test_dispatch_does_not_promote_unattested_history(self):
        import json
        tx = {'layout':LAYOUT,'independent_attestation':{}}
        d = {'status':'consistent_original_elemental_history','history': self.history,
             'legacy_predecessor_accepted':False,'formal_acceptance':False}
        with patch('mits_elemental_acceptance.verify_history',return_value=({},copy.deepcopy(d))):
            _, result = bind(None,IDENTITY,self.path,tx,'Inventory','Custodian',lambda _:json.dumps(self.att).encode())
            self.assertEqual(result['status'],'consistent_independently_bound_elemental_history')
            self.assertFalse(result['legacy_predecessor_accepted'])
            self.assertFalse(result['formal_acceptance'])
            with self.assertRaises(ValueError):
                bind(None,IDENTITY,self.path,tx,'Inventory','Custodian',lambda _:b'{}')


if __name__ == '__main__': unittest.main()
