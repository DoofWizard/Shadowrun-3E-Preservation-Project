import copy
import json
import unittest

import tw_fresh_two_record as fresh


class TestFreshScope(unittest.TestCase):
    def setUp(self):
        self.path = next(iter(fresh.PINS))
        self.source = {'manifest': fresh.MANIFEST, 'id': fresh.SOURCE, 'edition': 'SR3',
            'sha256': fresh.PDF_SHA, 'catalog': 'FanPro10653', 'publisher': 'FanPro',
            'physical_pages': 138}
        self.attestation = {'schema': fresh.LAYOUT, 'dated_utc': fresh.DATE,
            'source_recheck_sha256': fresh.REVIEW_SHA, 'owner_approval_sha256': fresh.APPROVAL_SHA,
            'paths': sorted(fresh.PINS), 'inventory_reviewer': 'inventory', 'custodian': 'custody',
            'source_peer_reviewer': 'source', 'historical_journals_recovered': False}
        self.evidence = {'layout': fresh.LAYOUT, 'owner_approval': 'approval',
            'dated_source_recheck': 'review', 'independent_attestation': 'attestation'}

    def reject(self, reason, path=None, source=None, ev=None, attestation=None):
        data = {'approval': b'approval', 'review': b'review',
                'attestation': json.dumps(attestation or self.attestation).encode()}
        sha = {b'approval': fresh.APPROVAL_SHA, b'review': fresh.REVIEW_SHA}
        with self.assertRaisesRegex(ValueError, reason):
            fresh.bind(None, source or self.source, path or self.path, ev or self.evidence,
                       'inventory', 'custody', None, None, None, sha.get, None, data.__getitem__)

    def test_refuses_any_other_record(self):
        self.reject('scope_mismatch', path='rules/some-other-rule.yml')

    def test_refuses_wrong_source(self):
        self.reject('scope_mismatch', source={**self.source, 'edition': 'SR2'})

    def test_refuses_historical_confirmation_in_fresh_slot(self):
        self.reject('invalid_evidence_shape', ev={**self.evidence, 'confirm': {}})

    def test_refuses_changed_owner_approval(self):
        self.reject('approved_evidence_digest_mismatch', ev={**self.evidence, 'owner_approval':'review'})

    def test_refuses_changed_source_recheck(self):
        self.reject('approved_evidence_digest_mismatch', ev={**self.evidence, 'dated_source_recheck':'approval'})

    def test_roles_must_be_distinct(self):
        self.reject('independent_roles_required', attestation={**self.attestation,
            'source_peer_reviewer':'CUSTODY'})

    def test_requires_both_exact_paths(self):
        self.reject('attestation_scope_mismatch', attestation={**self.attestation, 'paths':[self.path]})

    def test_refuses_invented_recovery(self):
        self.reject('attestation_scope_mismatch', attestation={**self.attestation, 'historical_journals_recovered':True})
