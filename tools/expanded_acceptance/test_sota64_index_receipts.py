"""Synthetic schema regressions; real archive diagnostics run separately."""
import copy
import hashlib
import json
import unittest
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, RECORDS, ADEPT_RECORDS, POWERS, METAMAGIC, GAMES_RECORDS, GAMES_CLASSES, WORD, SENSORS, EDGES, adapt, folios


class Sota64IndexTests(unittest.TestCase):
    def fixture(self, path):
        rid, p, q = (RECORDS | ADEPT_RECORDS | GAMES_RECORDS)[path]
        confirm = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                       path=path, record_id=rid, printed_pages=folios(p), pdf_pages=folios(q),
                       commit_sha='a'*40, readback_blob_sha='b'*40, expected_blob_sha='b'*40,
                       candidate_sha256='c'*64, immutable_sha256='d'*64)
        doc = dict(id=SOURCE, catalog_number='FanPro25004', publisher='FanPro', edition='SR3',
                   source_pdf_sha256=PDF_SHA, physical_pdf_pages=170,
                   verified_semantic_records=[dict(id=rid, path=path, range_printed=p[:], range_pdf=q[:],
                   content_class=GAMES_CLASSES.get(path, 'rule_exact'), commit='a'*40, blob='b'*40, gate='verified', contiguous_advance=False)])
        return confirm, doc

    def pack(self, doc):
        raw = json.dumps(doc).encode()
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        return dict(path=MANIFEST, commit_sha='e'*40, content_sha=blob, blob_sha=blob,
                    live_and_committed_readbacks_equal=True), raw

    def test_both_exact_schemas(self):
        for path in RECORDS:
            confirm, doc = self.fixture(path)
            r, raw = self.pack(doc)
            self.assertEqual(adapt(r, raw, MANIFEST, confirm, parse=json.loads),
                             ('e'*40, r['blob_sha'], MANIFEST, None, 'sota64-old-world-magic-index-receipt/v1'))

    def test_receipt_aliases_flags_and_bytes(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        r, raw = self.pack(doc)
        for bad in (dict(r, content_sha='0'*40), dict(r, live_and_committed_readbacks_equal=1),
                    dict(r, invented_parent='0'*40), dict(r, path='sources/manifests/Other.yml')):
            with self.assertRaises(ValueError):
                adapt(bad, raw, MANIFEST, c, parse=json.loads)
        with self.assertRaises(ValueError):
            adapt(r, raw+b' ', MANIFEST, c, parse=json.loads)

    def test_wrong_source_or_confirm(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        r, raw = self.pack(doc)
        for bad in (dict(c, source='other'), dict(c, status='preflighted'), dict(c, pdf_pages='999'),
                    dict(c, readback_blob_sha='0'*40), dict(c, candidate_sha256='x'), dict(c, path='rules/other.yml')):
            with self.assertRaises(ValueError):
                adapt(r, raw, MANIFEST, bad, parse=json.loads)

    def test_reject_wrong_scope_duplicate_and_gate(self):
        c, doc = self.fixture(next(iter(RECORDS)))
        for changes in ({'gate':'pending'}, {'range_pdf':[123,126]}, {'content_class':'campaign_guidance'},
                        {'contiguous_advance':0}, {'commit':'f'*40}, {'commit_sha':'a'*40}):
            bad = copy.deepcopy(doc); bad['verified_semantic_records'][0].update(changes)
            r, raw = self.pack(bad)
            with self.assertRaises(ValueError):
                adapt(r, raw, MANIFEST, c, parse=json.loads)
        bad = copy.deepcopy(doc); bad['verified_semantic_records'].append(bad['verified_semantic_records'][0])
        r, raw = self.pack(bad)
        with self.assertRaises(ValueError):
            adapt(r, raw, MANIFEST, c, parse=json.loads)

    def adept_fixture(self, path):
        c, doc = self.fixture(path)
        r, raw = self.pack(doc)
        if path == METAMAGIC:
            r = dict(status='verified', index_commit_sha=r['commit_sha'], index_blob_sha=r['blob_sha'],
                     index_sha256=hashlib.sha256(raw).hexdigest(), semantic_commit_sha=c['commit_sha'],
                     semantic_blob_sha=c['readback_blob_sha'], record_id=c['record_id'], source=SOURCE,
                     exact_bytes_match=True, global_contiguous_pages=0)
        return c, doc, r, raw

    def test_adept_receipts_through_inline_route(self):
        from inline_index_receipt import verify_bytes
        for path, name in ((POWERS, 'powers'), (METAMAGIC, 'metamagic')):
            c, doc, r, raw = self.adept_fixture(path)
            result = verify_bytes(json.dumps(r).encode(), raw, MANIFEST, 'e'*40,
                                  hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest(), confirm=c)
            self.assertEqual(result['schema'], f'sota64-adept-{name}-index-receipt/v1')
            self.assertFalse(result['formal_acceptance'])

    def test_adept_receipts_cannot_cross_schema(self):
        cp, dp, rp, bp = self.adept_fixture(POWERS)
        cm, dm, rm, bm = self.adept_fixture(METAMAGIC)
        for c, r, raw in ((cp, rm, bp), (cm, rp, bm)):
            with self.assertRaises(ValueError):
                adapt(r, raw, MANIFEST, c, parse=json.loads)

    def test_metamagic_rejects_false_flags_aliases_and_semantic_substitution(self):
        c, doc, r, raw = self.adept_fixture(METAMAGIC)
        for changes in ({'exact_bytes_match': 1}, {'global_contiguous_pages': False},
                        {'global_contiguous_pages': 1}, {'status':'indexed'},
                        {'index_sha256':'0'*64}, {'semantic_commit_sha':'0'*40},
                        {'semantic_blob_sha':'0'*40}, {'source':'other'},
                        {'record_id':'other'}, {'commit_sha':'0'*40}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                adapt(dict(r, **changes), raw, MANIFEST, c, parse=json.loads)

    def test_adept_rejects_changed_source_scope_registration(self):
        for path in ADEPT_RECORDS:
            c, doc, r, raw = self.adept_fixture(path)
            for change in ({'printed_pages':'1'}, {'pdf_pages':'1'}, {'record_id':'other'},
                           {'readback_blob_sha':'0'*40}, {'source':'other'}):
                with self.subTest(path=path, change=change), self.assertRaises(ValueError):
                    adapt(r, raw, MANIFEST, dict(c, **change), parse=json.loads)
            bad=copy.deepcopy(doc); bad['verified_semantic_records'].append(bad['verified_semantic_records'][0])
            new=json.dumps(bad).encode(); b=hashlib.sha1(f'blob {len(new)}\0'.encode()+new).hexdigest()
            rr=(dict(r, index_blob_sha=b, index_sha256=hashlib.sha256(new).hexdigest()) if path==METAMAGIC
                else dict(r, content_sha=b, blob_sha=b))
            with self.assertRaises(ValueError):
                adapt(rr, new, MANIFEST, c, parse=json.loads)

    def games_fixture(self, path):
        c, doc = self.fixture(path)
        r, raw = self.pack(doc)
        if path == SENSORS:
            r.update(local_exact_blob_matches=True, prior_index_409_resolved=True)
        elif path == EDGES:
            del r['content_sha']
            r['local_exact_blob_matches'] = True
        return c, doc, r, raw

    def test_games_receipts_through_inline_route(self):
        from inline_index_receipt import verify_bytes
        for path, name in ((WORD, 'word-recognition'), (SENSORS, 'sensor-options'), (EDGES, 'espionage-edges')):
            c, doc, r, raw = self.games_fixture(path)
            result = verify_bytes(json.dumps(r).encode(), raw, MANIFEST, 'e'*40, r['blob_sha'], confirm=c)
            self.assertEqual(result['schema'], f'sota64-{name}-index-receipt/v1')
            self.assertFalse(result['formal_acceptance'])

    def test_games_rejects_local_flags_and_receipt_aliases(self):
        for path in (WORD, SENSORS, EDGES):
            c, doc, r, raw = self.games_fixture(path)
            variants = [{'live_and_committed_readbacks_equal': 1}, {'manifest_path': MANIFEST}]
            if path in (SENSORS, EDGES): variants += [{'local_exact_blob_matches': 1}]
            if path == SENSORS: variants += [{'prior_index_409_resolved': False}, {'prior_index_409_resolved': 1}]
            if path != EDGES: variants += [{'content_sha': '0'*40}]
            else: variants += [{'content_sha': r['blob_sha']}]
            for change in variants:
                with self.subTest(path=path, change=change), self.assertRaises(ValueError):
                    adapt(dict(r, **change), raw, MANIFEST, c, parse=json.loads)

    def test_games_rejects_wrong_class_scope_and_duplicate(self):
        for path in GAMES_RECORDS:
            c, doc, r, raw = self.games_fixture(path)
            for change in ({'content_class':'campaign_guidance'}, {'range_pdf':[1,1]}, {'gate':'pending'},
                           {'contiguous_advance':0}, {'id':'other'}, {'path':'rules/other.yml'}):
                bad = copy.deepcopy(doc); bad['verified_semantic_records'][0].update(change)
                new = json.dumps(bad).encode(); b = hashlib.sha1(f'blob {len(new)}\0'.encode()+new).hexdigest()
                rr = dict(r, blob_sha=b)
                if 'content_sha' in rr: rr['content_sha']=b
                with self.subTest(path=path, change=change), self.assertRaises(ValueError):
                    adapt(rr, new, MANIFEST, c, parse=json.loads)
            bad=copy.deepcopy(doc);bad['verified_semantic_records'].append(bad['verified_semantic_records'][0])
            new=json.dumps(bad).encode();b=hashlib.sha1(f'blob {len(new)}\0'.encode()+new).hexdigest()
            rr=dict(r,blob_sha=b)
            if 'content_sha' in rr:rr['content_sha']=b
            with self.assertRaises(ValueError):
                adapt(rr,new,MANIFEST,c,parse=json.loads)


if __name__ == '__main__':
    unittest.main()
