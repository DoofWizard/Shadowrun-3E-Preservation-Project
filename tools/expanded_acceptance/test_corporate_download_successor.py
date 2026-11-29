"""Synthetic fail-closed regression tests; never original-source evidence."""
import copy
import json
import unittest
from unittest.mock import patch

from corporate_download_successor import (CHAIN, LAYOUT, PATH, RECORD, SOURCE,
    SOURCE_SHA, SOURCE_IDENTITY, check_transition, registrations, verify_attestation,
    bind_chain, verify_chain)


class ChainContract(unittest.TestCase):
    def setUp(self):
        self.a = {'record': RECORD, 'path': PATH, 'semantic_commit': 'a'*40}
        self.b = {'record': RECORD, 'path': PATH, 'semantic_commit': 'b'*40}
        self.before = {'id': SOURCE, CHAIN[0]: self.a}
        self.after = {**self.before, CHAIN[1]: self.b}
        self.history = [{'registration_key': k, 'semantic_commit': str(i)*40} for i,k in enumerate(CHAIN)]
        self.att = dict(protocol='sr3-cd-framework-chain-review/v1', source=SOURCE, source_sha256=SOURCE_SHA,
                        edition='SR3', catalog='FASA7125', publisher='FASA', path=PATH, record_id=RECORD,
                        revisions=self.history, baseline_reviewed_independently=True,
                        candidate_reviewed_independently=True, nested_text_reviewed=True,
                        historical_custody_and_chronology_reviewed=True, all_changed_fields_reviewed=True,
                        same_edition_confirmed=True, current_controls=True, reviewer='third reviewer',
                        original_review_locator='synthetic fixture only')

    def test_append_only_transition(self):
        check_transition(self.before, self.after, CHAIN[1], self.after, [CHAIN[0]])

    def test_reject_unrelated_manifest_edit(self):
        with self.assertRaisesRegex(ValueError, 'not_append_only'):
            check_transition(self.before, {**self.after, 'id': 'different'}, CHAIN[1], self.after, [CHAIN[0]])

    def test_reject_rewritten_history_and_stale_live_registration(self):
        for key in CHAIN[:2]:
            changed = copy.deepcopy(self.after)
            changed[key]['semantic_commit'] = 'c'*40
            with self.assertRaisesRegex(ValueError, 'registration_changed'):
                check_transition(self.before, self.after, CHAIN[1], changed, [CHAIN[0]])

    def test_reject_hidden_or_unknown_revisions(self):
        for doc in ({'other': self.a}, {'nested': [self.b]}, {CHAIN[0]: {'record_id': RECORD, 'record_path': PATH}}):
            with self.assertRaisesRegex(ValueError, 'unknown_registration'):
                registrations(doc)

    def test_reject_cyclic_manifest(self):
        doc = {}; doc['cycle'] = doc
        with self.assertRaisesRegex(ValueError, 'cyclic_manifest'):
            registrations(doc)

    def test_reject_missing_or_preexisting_transition(self):
        for before, after, prior in ((self.before, self.before, [CHAIN[0]]), (self.after, self.after, [CHAIN[0]])):
            with self.assertRaises(ValueError):
                check_transition(before, after, CHAIN[1], self.after, prior)

    def test_independent_attestation_contract(self):
        verify_attestation(self.att, self.history, 'inventory', 'custodian')
        for change in ({'reviewer': 'inventory'}, {'reviewer': 'custodian'}, {'current_controls': 1},
                       {'historical_custody_and_chronology_reviewed': False}, {'revisions': self.history[1:]},
                       {'revisions': list(reversed(self.history))}, {'source_sha256': 'f'*64},
                       {'original_review_locator': ''}):
            with self.assertRaisesRegex(ValueError, 'independent_custody'):
                verify_attestation({**self.att, **change}, self.history, 'inventory', 'custodian')

    def test_missing_attestation_blocks_before_replay(self):
        with self.assertRaisesRegex(ValueError, 'independent_custody'):
            bind_chain(None, SOURCE_IDENTITY, PATH, {'layout': LAYOUT}, 'inventory', 'custodian', None, None)

    def test_wrong_source_or_incomplete_chain_blocks(self):
        with self.assertRaisesRegex(ValueError, 'source_identity'):
            verify_chain(None, {**SOURCE_IDENTITY, 'edition': 'SR2'}, [], None, None)
        with self.assertRaisesRegex(ValueError, 'all_four'):
            verify_chain(None, SOURCE_IDENTITY, [{}], None, None)

    def test_layout_dispatch_cannot_promote_unattested_diagnostic(self):
        diag = {'status': 'consistent_original_chain_bytes', 'revisions': self.history, 'formal_acceptance': False}
        with patch('corporate_download_successor.verify_chain', return_value=({'id': RECORD}, diag.copy())):
            transaction = {'layout': LAYOUT, 'revisions': [], 'independent_attestation': self.att}
            rec, result = bind_chain(None, SOURCE_IDENTITY, PATH, transaction, 'inventory', 'custodian', None,
                                     lambda a: json.dumps(a).encode())
            self.assertEqual(result['status'], 'consistent_independently_bound_chain')
            self.assertFalse(result['formal_acceptance'])
            transaction['independent_attestation'] = {**self.att, 'reviewer': 'inventory'}
            with self.assertRaisesRegex(ValueError, 'independent_custody'):
                bind_chain(None, SOURCE_IDENTITY, PATH, transaction, 'inventory', 'custodian', None, lambda a: json.dumps(a).encode())


if __name__ == '__main__':
    unittest.main()
