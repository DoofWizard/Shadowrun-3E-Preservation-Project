"""Synthetic negative/positive checks for three scoped MitS receipt layouts."""
import copy
import json
import unittest
import yaml
from inline_index_receipt import verify_bytes, blob, digest

MP = 'sources/manifests/MitS.yml'
SHA = 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
SC, IC, PRIOR = 'a' * 40, 'b' * 40, 'c' * 40


class ActiveMitSReceiptTests(unittest.TestCase):
    def fixture(self, scope):
        name, pp, pdf, pr, ph, cls = scope
        path = ('rules/magic/' if cls == 'rule_exact' else 'procedures/magic/') + name + '.yml'
        rid = ('rule.magic.' if cls == 'rule_exact' else 'procedure.magic.') + name
        semantic = yaml.safe_dump({'id': rid, 'source': 'source.mits', 'printed_pages': pp, 'pdf_pages': pdf, 'edition_scope': 'SR3', 'content_class': [cls]}).encode()
        sb = blob(semantic)
        confirm = {'path': path, 'record_id': rid, 'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': 'source.mits', 'pdf_sha256': SHA, 'printed_pages': pp, 'pdf_pages': pdf, 'commit_sha': SC, 'expected_blob_sha': sb, 'readback_blob_sha': sb, 'candidate_sha256': digest(semantic), 'immutable_sha256': 'd' * 64}
        row = {'record_id': rid, 'path': path, 'commit': SC, 'blob': sb, 'gate': 'verified', 'range_printed': pr, 'range_pdf': ph, 'source_sha256': SHA, 'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'], 'original_image_review': 'complete_for_record', 'global_page_credit': 0}
        manifest = {'id': 'source.mits', 'catalog_number': 'FASA7907', 'publisher': 'FASA Corporation', 'edition': 'SR3', 'source_pdf_sha256': SHA, 'verified_source_specific_rule_sections': [row]}
        snapshot = yaml.safe_dump(manifest).encode()
        receipt = {'commit': IC, 'blob': blob(snapshot), 'bytes': len(snapshot), 'sha256': digest(snapshot), 'exact_readback': True, 'prior_blob': PRIOR, 'global_page_credit': 0}
        if cls == 'rule_exact':
            receipt['main_readback_matches'] = True
        else:
            receipt['semantic_readback'] = {'commit': SC, 'blob': sb, 'bytes': len(semantic), 'exact_readback': True}
        return receipt, snapshot, confirm, semantic

    def run_check(self, r, m, c, s, parent=PRIOR, pointer='/verified_source_specific_rule_sections/0'):
        return verify_bytes(json.dumps(r).encode(), m, MP, IC, blob(m), parent, confirm=c, semantic_raw=s, index_pointer=pointer)

    scopes = [('astral-projection-loss', '31', '32', [31, 31], [32, 32], 'rule_exact'), ('talismongering', '40-42', '41-43', [40, 42], [41, 43], 'rule_procedure'), ('alchemy', '40,42', '41,43', [40, 42], [41, 43], 'rule_procedure')]

    def test_three_scoped_layouts(self):
        for scope in self.scopes:
            with self.subTest(scope=scope[0]):
                result = self.run_check(*self.fixture(scope))
                self.assertTrue(result['receipt_prior_blob_checked'])
                self.assertFalse(result['formal_acceptance'])

    def test_receipt_mutations_rejected(self):
        for scope in self.scopes:
            for key, val in [('bytes', 0), ('sha256', '0'*64), ('exact_readback', 1), ('global_page_credit', False), ('prior_blob', '0'*40), ('extra', True)]:
                r,m,c,s = self.fixture(scope); r[key] = val
                with self.subTest(scope=scope[0], key=key), self.assertRaises(ValueError):
                    self.run_check(r,m,c,s)

    def test_semantic_readback_mutations(self):
        for scope in self.scopes:
            r,m,c,s = self.fixture(scope)
            if 'semantic_readback' in r:
                r['semantic_readback']['exact_readback'] = 1
            else:
                r['main_readback_matches'] = False
            with self.assertRaises(ValueError):
                self.run_check(r,m,c,s)

    def test_confirm_identity_and_bytes(self):
        for key,val in [('source','wrong'), ('pdf_pages','99'), ('status','preflighted'), ('immutable_sha256','x'*64), ('candidate_sha256','0'*64), ('readback_blob_sha','0'*40)]:
            r,m,c,s = self.fixture(self.scopes[2]); c[key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_check(r,m,c,s)
        r,m,c,s = self.fixture(self.scopes[0])
        with self.assertRaises(ValueError):
            self.run_check(r,m,c,s+b'\n')

    def test_wrong_parent_and_pointer(self):
        for parent,pointer in [(None,'/verified_source_specific_rule_sections/0'), ('0'*40,'/verified_source_specific_rule_sections/0'), (PRIOR,'/other/0')]:
            with self.assertRaises(ValueError):
                self.run_check(*self.fixture(self.scopes[0]),parent=parent,pointer=pointer)

    def test_changed_registration_even_with_rehashed_snapshot(self):
        for change in ('duplicate','gate','page','credit','source'):
            r,m,c,s = self.fixture(self.scopes[1]); doc=yaml.safe_load(m); rows=doc['verified_source_specific_rule_sections']
            if change == 'duplicate': rows.append(copy.deepcopy(rows[0]))
            elif change == 'gate': rows[0]['gate']='preflighted'
            elif change == 'page': rows[0]['range_pdf']=[40,43]
            elif change == 'credit': rows[0]['global_page_credit']=False
            else: doc['source_pdf_sha256']='0'*64
            m=yaml.safe_dump(doc).encode(); r.update(blob=blob(m),bytes=len(m),sha256=digest(m))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_check(r,m,c,s)


class MitSP162IdolReceiptTests(unittest.TestCase):
    def fixture(self, name):
        path = 'options/magic/idol-' + name + '.yml'
        rid = 'option.magic.idol-' + name
        semantic = yaml.safe_dump({'id': rid, 'source': 'source.mits', 'printed_pages': '162', 'pdf_pages': '163', 'edition_scope': 'SR3', 'content_class': ['character_option']}).encode()
        sb = blob(semantic)
        confirm = {'path': path, 'record_id': rid, 'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': 'source.mits', 'pdf_sha256': SHA, 'printed_pages': '162', 'pdf_pages': '163', 'commit_sha': SC, 'expected_blob_sha': sb, 'readback_blob_sha': sb, 'candidate_sha256': digest(semantic), 'immutable_sha256': 'd' * 64}
        row = {'record_id': rid, 'path': path, 'commit': SC, 'blob': sb, 'gate': 'verified', 'range_printed': [162, 162], 'range_pdf': [163, 163], 'source_sha256': SHA, 'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'], 'original_image_review': 'complete_for_record', 'global_page_credit': 0}
        snapshot = yaml.safe_dump({'id': 'source.mits', 'catalog_number': 'FASA7907', 'publisher': 'FASA Corporation', 'edition': 'SR3', 'source_pdf_sha256': SHA, 'verified_source_specific_rule_sections': [row]}).encode()
        return {'commit': IC, 'blob': blob(snapshot), 'bytes': len(snapshot), 'exact_text_match': True, 'exact_git_blob_match': True}, snapshot, confirm, semantic

    def check(self, r, m, c, s, pointer='/verified_source_specific_rule_sections/0'):
        return verify_bytes(json.dumps(r).encode(), m, MP, IC, blob(m), confirm=c, semantic_raw=s, index_pointer=pointer)

    def test_three_idol_receipts_do_not_invent_parent_proof(self):
        for name in ('sky-father', 'wild-huntsman', 'trickster'):
            result = self.check(*self.fixture(name))
            self.assertFalse(result['receipt_prior_blob_checked'])
            self.assertIsNone(result['receipt_prior_blob'])
            self.assertFalse(result['formal_acceptance'])

    def test_reject_non_scoped_record_and_bad_flags(self):
        with self.assertRaises(ValueError):
            self.check(*self.fixture('other'))
        for k, v in [('exact_text_match', 1), ('exact_git_blob_match', False), ('bytes', 0), ('prior_blob', PRIOR)]:
            r,m,c,s = self.fixture('trickster'); r[k] = v
            with self.subTest(key=k), self.assertRaises(ValueError):
                self.check(r,m,c,s)

    def test_reject_semantic_or_registration_changes(self):
        r,m,c,s = self.fixture('sky-father')
        with self.assertRaises(ValueError):
            self.check(r,m,c,s+b'\n')
        for change in ('duplicate','wrong_page','global_credit','bad_source','wrong_gate'):
            r,m,c,s = self.fixture('sky-father'); doc=yaml.safe_load(m); rows=doc['verified_source_specific_rule_sections']
            if change == 'duplicate': rows.append(copy.deepcopy(rows[0]))
            elif change == 'wrong_page': rows[0]['range_pdf']=[162,162]
            elif change == 'global_credit': rows[0]['global_page_credit']=1
            elif change == 'bad_source': rows[0]['source_sha256']='0'*64
            else: rows[0]['gate']='preflighted'
            m=yaml.safe_dump(doc).encode(); r.update(blob=blob(m),bytes=len(m))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(r,m,c,s)
