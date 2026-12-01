"""Fail-closed ratings chain tests; synthetic attestations are test fixtures only."""
import copy
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from corporate_ratings_chain import (CHAIN, PATH, RECORD, LAYOUT, SID, SHA, SOURCE, FOLIOS,
                                     attest, bind_chain, scope, transition, validate_revision_list,
                                     example_delta, verify_chain, EXAMPLES)
from validator import Git, parse, artifact
from test_validator import art


class RatingsChainTests(unittest.TestCase):
    def setUp(self):
        self.entry = {'record': RECORD, 'path': PATH, 'confirmation': 'verified'}
        self.before = {'id': SID, CHAIN[0]: copy.deepcopy(self.entry)}
        self.after = {**self.before, CHAIN[1]: copy.deepcopy(self.entry)}
        self.history = [{'registration_key': k, 'semantic_commit': str(i)*40} for i,k in enumerate(CHAIN)]
        self.att = dict(protocol='sr3-cd-ratings-chain-review/v1', source=SID, source_sha256=SHA,
                        edition='SR3', catalog='FASA7125', publisher='FASA', path=PATH, record_id=RECORD,
                        printed_pages='119-125', pdf_pages='125-131', printed_to_pdf=FOLIOS,
                        unnumbered_illustration_pdf=127, revisions=self.history,
                        baseline_reviewed_independently=True, candidate_reviewed_independently=True,
                        nested_text_reviewed=True, historical_custody_and_chronology_reviewed=True,
                        all_changed_fields_reviewed=True, legacy_predecessor_scope_reviewed=True,
                        legacy_predecessor_not_certified=True, same_edition_confirmed=True,
                        current_source_local_version_controls=True, original_discrepancies_preserved=True,
                        reviewer='Synthetic witness', original_review_locator='Synthetic fixture only')
        self.revisions = [{'registration_key': k, 'prewrite_archive': art(b'pre'),
                           'confirmed_archive': art(b'post')} for k in CHAIN]
        self.transaction = {'layout': LAYOUT, 'revisions': self.revisions,
                            'independent_attestation': art(json.dumps(self.att).encode())}

    def test_exact_scope(self):
        self.assertTrue(scope(SOURCE, PATH))
        for k in SOURCE:
            self.assertFalse(scope({**SOURCE, k: None}, PATH))
        self.assertFalse(scope(SOURCE, 'rules/other.yml'))

    def test_order_and_complete_original_archives_required(self):
        validate_revision_list(self.revisions)
        for invalid in ([], self.revisions[:1], self.revisions[::-1], [self.revisions[0], self.revisions[0]],
                        [{**self.revisions[0], 'extra': True}, self.revisions[1]]):
            with self.assertRaises(ValueError): validate_revision_list(invalid)

    def test_append_transition(self):
        transition(self.before, self.after, self.after)
        for after,live in (({**self.after,'id':'other'}, self.after),
                           (self.before,self.after),
                           (self.after,{**self.after,'duplicate':self.entry})):
            with self.assertRaises(ValueError): transition(self.before, after, live)
        changed=copy.deepcopy(self.after); changed[CHAIN[0]]['confirmation']='pending'
        with self.assertRaises(ValueError): transition(self.before, self.after, changed)

    def test_example_delta_no_unrelated_changes(self):
        prior={'data':{'source_examples':{},'unchanged':1}}
        new=copy.deepcopy(prior)
        for key in EXAMPLES:
            p=123 if key.endswith('security') else 122
            new['data']['source_examples'][key]={'printed_page':p,'pdf_page':p+6,
                'scope':'worked example only; not a general reduction formula' if p==123 else 'worked example only'}
        example_delta(prior,new)
        changed=copy.deepcopy(new); changed['data']['unchanged']=2
        with self.assertRaisesRegex(ValueError,'ratings_unrelated_canonical_change'): example_delta(prior,changed)
        changed=copy.deepcopy(new); changed['data']['source_examples'][EXAMPLES[0]]['printed_page']=123
        with self.assertRaisesRegex(ValueError,'ratings_example_scope'): example_delta(prior,changed)

    def test_exact_independence_and_history(self):
        attest(self.att,self.history,'inventory','custodian')
        for k in self.att:
            invalid=dict(self.att); del invalid[k]
            with self.subTest(key=k), self.assertRaises(ValueError): attest(invalid,self.history,'inventory','custodian')
        for edit in ({'reviewer':' inventory '},{'reviewer':'custodian'},{'historical_custody_and_chronology_reviewed':1},
                     {'revisions':self.history[::-1]},{'legacy_predecessor_not_certified':False},
                     {'unnumbered_illustration_pdf':126},{'edition':'SR2'},{'original_review_locator':''}):
            with self.subTest(edit=edit), self.assertRaises(ValueError): attest({**self.att,**edit},self.history,'inventory','custodian')
        with self.assertRaises(ValueError): attest(self.att,self.history,'same',' Same ')

    def test_missing_attestation_cannot_promote_diagnostic(self):
        with self.assertRaisesRegex(ValueError,'independent_custody'):
            bind_chain(None,SOURCE,PATH,{'layout':LAYOUT},'inventory','custodian',parse,artifact)
        d={'status':'consistent_original_ratings_chain_bytes','revisions':self.history,
           'layout':LAYOUT,'independent_custody_verified':False,'formal_acceptance':False}
        with patch('corporate_ratings_chain.verify_chain', return_value=({'id':RECORD},d.copy())):
            _, result=bind_chain(None,SOURCE,PATH,self.transaction,'inventory','custodian',parse,artifact)
            self.assertEqual(result['status'],'consistent_independently_bound_ratings_chain')
            self.assertFalse(result['formal_acceptance'])
            bad={**self.transaction,'independent_attestation':art(b'{}')}
            with self.assertRaisesRegex(ValueError,'independent_custody'):
                bind_chain(None,SOURCE,PATH,bad,'inventory','custodian',parse,artifact)

    def triage(self,tx,source=SOURCE):
        from blocker_triage import scan
        from test_blocker_triage import TriageTests
        f=TriageTests(); f.setUp(); f.review['source']=source.copy(); f.bindings['a']['path']=PATH
        f.evidence['transactions']={PATH:tx}
        return scan(f.review,f.bindings,f.evidence)

    def test_triage_recognizes_complete_transaction_without_accepting(self):
        r=self.triage(self.transaction)
        self.assertFalse(r['formal_acceptance'])
        self.assertFalse(any(x['category']=='receipt' for x in r['blockers']))

    def test_triage_names_missing_or_ordered_artifacts(self):
        r=self.triage({'layout':LAYOUT,'revisions':[]})
        codes={x['code'] for x in r['blockers']}
        self.assertIn('ratings_two_original_revisions_required',codes)
        self.assertIn('ratings_chain_independent_custody_and_predecessor_review_required',codes)
        self.assertNotIn('ratings_layout_or_source_mismatch',codes)
        tx={**self.transaction,'revisions':self.revisions[::-1]}
        self.assertTrue(any(x['code'].startswith('ratings_original_revision_order') for x in self.triage(tx)['blockers']))
        self.assertIn('ratings_layout_or_source_mismatch',{x['code'] for x in self.triage(self.transaction,{**SOURCE,'edition':'SR2'})['blockers']})
        tx=copy.deepcopy(self.transaction); tx['revisions'][1]['confirmed_archive']['sha256']='0'*64
        self.assertTrue(any(x['code'].startswith('ratings_chain_artifact_pin_mismatch') for x in self.triage(tx)['blockers']))

    def test_validator_dispatch(self):
        from test_validator import AcceptanceTests
        f=AcceptanceTests(); f.setUp(); f.evidence['transactions'][f.path]={'layout':LAYOUT}
        with patch('corporate_ratings_chain.bind_chain',side_effect=ValueError('ratings_chain_independent_custody_and_predecessor_review_required')) as adapter:
            with self.assertRaisesRegex(ValueError,'ratings_chain_independent_custody'):
                f.run_assess()
            adapter.assert_called_once()


@unittest.skipUnless(os.environ.get('SR3_CD_HISTORY_HEAD'), 'requires authorized original archives and complete history')
class ActualRatingsArchives(unittest.TestCase):
    def test_original_chain_remains_uncertified(self):
        root=Path(os.environ['SR3_CD_ARCHIVE_DIR']); head=os.environ['SR3_CD_HISTORY_HEAD']
        repo=os.environ['SR3_CD_HISTORY_REPO']
        prefixes=('FASA7125-20261129-ratings','FASA7125-20261201-rating-examples')
        pins=(('211d6dd7a8d5be099c8b797ef0a6fd687b888a9edce45db346a208974582cbb4','71022fb2289cffbb2d0c7765f0bb2cd4e4134f8e1b394bfc6eb6b20e3ab1b823'),
              ('f3546e2db312c81de59c8a3ebba8dc0b7ccdffbe0c86cc24180f66960e751ba8','8e1301b4c2f46a5d40c8cde83758734b78550602cf36f828055f4004d7868e04'))
        revisions=[]
        for key,stem,expected in zip(CHAIN,prefixes,pins):
            a,b=(art((root/(stem+s+'.zip')).read_bytes()) for s in ('-prewrite','-confirmed'))
            self.assertEqual((a['sha256'],b['sha256']),expected)
            revisions.append({'registration_key':key,'prewrite_archive':a,'confirmed_archive':b})
        git=Git(repo,head)
        record,d=verify_chain(git,SOURCE,revisions,parse,artifact)
        self.assertEqual(record['id'],RECORD)
        self.assertEqual(d['status'],'consistent_original_ratings_chain_bytes')
        self.assertFalse(d['independent_custody_verified']); self.assertFalse(d['formal_acceptance'])
        self.assertTrue(d['present_day_prepare_rechecked']); self.assertTrue(d['present_day_confirm_rechecked'])
        self.assertEqual(d['revisions'][1]['semantic_blob'],'9478d1c7a721af01c8aba188c5a5ee2bb3b76a14')
        with self.assertRaisesRegex(ValueError,'independent_custody'):
            bind_chain(git,SOURCE,PATH,{'layout':LAYOUT,'revisions':revisions},'inventory','custodian',parse,artifact)


if __name__=='__main__': unittest.main()
