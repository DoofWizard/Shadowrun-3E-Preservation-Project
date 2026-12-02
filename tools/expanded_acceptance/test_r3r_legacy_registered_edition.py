"""Synthetic real-Git tests for a narrow edition identity route."""
import copy
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from r3r_legacy_registered_edition import REGISTERED, matches
from validator import Git, parse, ptr, blob, encoded, R3R_SHEET_SOURCE


class RegisteredEditionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-q'); self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.source = dict(R3R_SHEET_SOURCE)
        self.mp = self.source['manifest']; self.path = 'rules/fixture.yml'
        self.manifest = {'id': self.source['id'], 'catalog_number': self.source['catalog'],
                         'publisher': self.source['publisher'], 'edition': 'Shadowrun Third Edition',
                         'source_pdf_sha256': self.source['sha256'], 'verified_semantic_records': []}
        self.write(self.mp, self.manifest); self.commit('base')
        self.record = {'id': 'rule.fixture', 'source': self.source['id'], 'edition_scope': 'SR3 revised vehicle listing',
                       'printed_pages': '169', 'pdf_pages': '171', 'content_class': ['equipment_stat'],
                       'data': {'cost': 4}}
        self.digest = blob(self.write(self.path, self.record)); self.semantic = self.commit('semantic')
        self.entry = {'id': self.record['id'], 'path': self.path, 'commit': self.semantic, 'blob': self.digest,
                      'gate': 'verified', 'original_source_sha256': self.source['sha256'], 'content_class': 'equipment_stat'}
        self.manifest['verified_semantic_records'] = [self.entry]
        self.write(self.mp, self.manifest); self.index = self.commit('index')
        self.binding = (self.record['id'], self.digest, self.semantic, self.index, '/verified_semantic_records/0',
                        self.record['edition_scope'], '169', '171', 'equipment_stat')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE).decode().strip()

    def write(self, path, obj):
        dest = self.root / path; dest.parent.mkdir(parents=True, exist_ok=True)
        raw = encoded(obj); dest.write_bytes(raw); self.git('add', '--', path); return raw

    def commit(self, msg):
        self.git('commit', '-qm', msg); return self.git('rev-parse', 'HEAD')

    def check(self, source=None, record=None, binding=None):
        with patch.dict(REGISTERED, {self.path: self.binding if binding is None else binding}, clear=True):
            return matches(Git(self.root, self.git('rev-parse', 'HEAD')), self.source if source is None else source,
                           self.path, self.record if record is None else record, parse, ptr, blob, encoded)

    def test_exact_identity_and_actual_index_transition(self):
        self.assertEqual(len(REGISTERED), 6)
        self.assertTrue(self.check())

    def test_wrong_identity_or_record(self):
        for k in self.source:
            self.assertFalse(self.check(source={**self.source, k: 'wrong'}))
        for k in ('source', 'id', 'edition_scope', 'printed_pages', 'pdf_pages', 'content_class'):
            self.assertFalse(self.check(record={**self.record, k: 'wrong'}))

    def test_changed_live_record(self):
        self.write(self.path, {**self.record, 'data': {'cost': 5}}); self.commit('changed record')
        self.assertFalse(self.check())

    def test_wrong_or_missing_index_source_hash(self):
        for entry in ({**self.entry, 'original_source_sha256': 'wrong'},
                      {k: v for k, v in self.entry.items() if k != 'original_source_sha256'}):
            self.write(self.mp, {**self.manifest, 'verified_semantic_records': [entry]}); self.commit('invalid index')
            self.assertFalse(self.check())

    def test_duplicate_or_metadata_only_transition(self):
        self.write(self.mp, {**self.manifest, 'verified_semantic_records': [self.entry, self.entry]}); self.commit('duplicate')
        self.assertFalse(self.check())
        self.write(self.mp, {**self.manifest, 'note': 'cosmetic'}); new = self.commit('metadata only')
        altered = (*self.binding[:3], new, *self.binding[4:])
        self.assertFalse(self.check(binding=altered))
