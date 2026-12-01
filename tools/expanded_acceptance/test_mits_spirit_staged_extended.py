"""Regression checks for the three newly observed staged entity receipts."""
import io
import json
import os
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from mits_spirit_staged_receipt import (EXTENDED_SCOPES, IDENTITY, LAYOUT, archive,
    bind, check_archives, scope, sha, verify_history)
from validator import Git
from binding_schema import substantive_pointer

D = Path(os.environ.get('SR3_MITS_EXTENDED_ARCHIVE_DIR', '.'))
R = Path(os.environ.get('SR3_MITS_EXTENDED_HISTORY_REPO', '.'))
HEAD = os.environ.get('SR3_MITS_EXTENDED_HISTORY_HEAD', '')
FREE = 'entities/spirits/free-spirit.yml'
LOA = 'entities/spirits/loa.yml'
QUEEN = 'entities/spirits/insect-queen-mother.yml'
FILES = {FREE: ('free-spirit-origin-energy', 'prewrite'),
         LOA: ('loa-entity', 'confirmed-prewrite'),
         QUEEN: ('queen-mother-entity', 'prewrite')}


def pair(path):
    stem, suffix = FILES[path]
    return ((D / f'MitS-{stem}-20261201-{suffix}.zip').read_bytes(),
            (D / f'MitS-{stem}-20261201-confirmed.zip').read_bytes())


def mutate(raw, name, fn):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, 'w') as dst:
        for info in src.infolist():
            b = src.read(info)
            if info.filename == name: b = fn(b)
            if b is not None: dst.writestr(info, b)
    return out.getvalue()


def edit(key, value):
    def apply(raw):
        obj = json.loads(raw)
        obj[key] = value
        return json.dumps(obj).encode()
    return apply


class ScopeTests(unittest.TestCase):
    def test_exact_new_scopes(self):
        for p in EXTENDED_SCOPES:
            self.assertTrue(scope(IDENTITY,p))
            self.assertFalse(scope(dict(IDENTITY,edition='SR2'),p))
            with self.assertRaisesRegex(ValueError,'independent_custody'):
                bind(None,IDENTITY,p,{'layout':LAYOUT},'Reviewer','Custodian',None)
        self.assertFalse(scope(IDENTITY,'entities/spirits/loa-other.yml'))

    def test_free_spirit_initial_energy_binding(self):
        b = dict(path=FREE,pointer='/intrinsic/initial_spirit_energy')
        f = dict(kind='rule',value=1,**{'class':'rule_exact'})
        page = dict(printed=114,pdf=115)
        self.assertTrue(substantive_pointer(b,f,IDENTITY,page))
        for key in IDENTITY:
            self.assertFalse(substantive_pointer(b,f,dict(IDENTITY,**{key:None}),page))
        for bad in (dict(printed=113,pdf=114),dict(printed=114,pdf=114),dict(printed='114',pdf=115)):
            self.assertFalse(substantive_pointer(b,f,IDENTITY,bad))
        for bad in (dict(b,path=LOA),dict(b,pointer='/intrinsic/initial_spirit_energy/extra'),dict(b,mode='external')):
            self.assertFalse(substantive_pointer(bad,f,IDENTITY,page))
        self.assertFalse(substantive_pointer(b,dict(f,kind='summary'),IDENTITY,page))

    def test_directory_cannot_be_extra_member(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out,'w') as z: z.writestr('journal/',b'')
        b = out.getvalue()
        with self.assertRaisesRegex(ValueError,'members_mismatch'):
            archive(b,sha(b),set())

    def test_nonempty_directory_rejected(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out,'w') as z: z.writestr('journal/',b'wrong')
        b = out.getvalue()
        with self.assertRaisesRegex(ValueError,'unsafe_member'):
            archive(b,sha(b),{'journal/'})


@unittest.skipUnless(HEAD, 'requires authorized original archive pairs and full history')
class ProductionTests(unittest.TestCase):
    def test_actual_pairs(self):
        for p in FILES:
            a,b=pair(p)
            d=verify_history(Git(R,HEAD),IDENTITY,p,a,b,sha(a),sha(b))
            self.assertEqual(d['status'],'BLOCKED')
            self.assertTrue(d['present_day_prepare_rechecked'])
            self.assertTrue(d['present_day_confirm_rechecked'])
            self.assertFalse(d['formal_acceptance'])
            self.assertFalse(d['legacy_predecessor_accepted'])
            self.assertEqual(d['history']['original_review_source_hash_present'],p != LOA)

    def test_prior_archive_tampering(self):
        a,b=pair(FREE)
        a=mutate(a,'prior.yml',lambda x:x+b' ')
        b=mutate(b,'prior.yml',lambda x:x+b' ')
        with self.assertRaisesRegex(ValueError,'archived_prior_mismatch'):
            check_archives(a,b,sha(a),sha(b),FREE)

    def test_wrong_index_counts_and_credit(self):
        a,b=pair(QUEEN)
        for k,v in [('registrations',0),('distinct_paths',0),('global_page_credit',1),('manifest_sha256','0'*64)]:
            bad=mutate(b,'index.json',edit(k,v))
            with self.subTest(key=k),self.assertRaisesRegex(ValueError,'index_receipt_mismatch'):
                check_archives(a,bad,sha(a),sha(bad),QUEEN)

    def test_wrong_source_hash_rejected_even_for_loa(self):
        a,b=pair(LOA)
        a=mutate(a,'review.json',edit('source_sha256','0'*64))
        b=mutate(b,'review.json',edit('source_sha256','0'*64))
        with self.assertRaisesRegex(ValueError,'review_source_hash'):
            check_archives(a,b,sha(a),sha(b),LOA)

    def test_unrecognized_index_parent(self):
        a,b=pair(FREE)
        with patch('mits_spirit_staged_receipt.FREE_INDEX_PARENT','0'*40):
            with self.assertRaisesRegex(ValueError,'index_parent'):
                verify_history(Git(R,HEAD),IDENTITY,FREE,a,b,sha(a),sha(b))

    def test_unrecognized_prior_mentions(self):
        a,b=pair(LOA)
        with patch('mits_spirit_staged_receipt.LOA_SUBTYPE_MENTIONS',[]):
            with self.assertRaisesRegex(ValueError,'prior_manifest_history_requires_review'):
                verify_history(Git(R,HEAD),IDENTITY,LOA,a,b,sha(a),sha(b))


if __name__=='__main__': unittest.main()
