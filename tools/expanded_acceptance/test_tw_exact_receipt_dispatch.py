"""Synthetic narrow-dispatch tests; contains no private archives."""
import unittest
from unittest.mock import patch

import tw_legacy_index_receipts as adapter


class WastelandsDispatch(unittest.TestCase):
    def test_original_and_two_new_exact_cases(self):
        for path, (semantic, _) in adapter.HISTORICAL.items():
            with self.subTest(path=path):
                self.assertTrue(adapter.applies(adapter.MANIFEST, {'path': path, 'commit_sha': semantic}))
        for path, semantic in adapter.EXTRA:
            for field, value in [('path', path + '.other'), ('commit_sha', '0'*40)]:
                with self.subTest(path=path, mutated=field):
                    data={'path':path,'commit_sha':semantic}
                    self.assertTrue(adapter.applies(adapter.MANIFEST, data))
                    self.assertFalse(adapter.applies('sources/manifests/Matrix.yml', data))
                    data[field]=value
                    self.assertFalse(adapter.applies(adapter.MANIFEST,data))
        self.assertFalse(adapter.applies(adapter.MANIFEST, {'path': []}))
        self.assertFalse(adapter.applies(adapter.MANIFEST, {'path': 'bad', 'commit_sha': {}}))

    def test_extra_cases_reject_wrong_transaction_and_raw_blobs(self):
        p='rules/hazards/synthetic.yml'; s='a'*40; i='b'*40; parent='c'*40
        confirm={'path':p,'commit_sha':s}
        t={'confirm':confirm,'index_commit':i}
        tr={'index_commit':i,'index_parent':parent,'status':'new_or_changed_verified_registration'}
        class Git:
            def read(self, path, ref):
                return data[path,ref]
        data={(p,s):b'synthetic semantic', (adapter.MANIFEST,i):b'synthetic index',
              (adapter.MANIFEST,parent):b'synthetic parent'}
        pins=tuple(adapter.blob(data[k]) for k in
                   [(adapter.MANIFEST,i),(adapter.MANIFEST,parent),(p,s)])
        with patch.object(adapter,'EXTRA',{(p,s):(i,*pins)}):
            wrong=dict(tr,index_commit='d'*40)
            with self.assertRaisesRegex(ValueError,'tw_historical_index_commit'):
                adapter.verify_original(Git(),b'',b'',t,wrong,None)
            for k in data:
                raw=data[k]; data[k]=raw+b' tampered'
                with self.subTest(revision=k[1]),self.assertRaisesRegex(ValueError,'tw_exact_transaction_blob_pins'):
                    adapter.verify_original(Git(),b'',b'',t,tr,None)
                data[k]=raw


if __name__ == '__main__':
    unittest.main()
