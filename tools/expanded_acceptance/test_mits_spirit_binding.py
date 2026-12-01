"""Synthetic contract checks for the 11 source-reviewed intrinsic locations."""
import unittest
from binding_schema import substantive_pointer

SOURCE = dict(id='source.mits', catalog='FASA7907', publisher='FASA Corporation',
              edition='SR3', physical_pages=178, manifest='sources/manifests/MitS.yml',
              sha256='d96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427')
FIELD = {'class': 'rule_exact', 'kind': 'rule'}
ROWS = [
    ('watcher', 100, 'karma_points_maximum'),
    ('watcher', 101, 'attributes/rating_basis'),
    ('watcher', 101, 'plane'),
    ('watcher', 101, 'materialization'),
    ('watcher', 101, 'metaplanar_travel'),
    ('watcher', 101, 'astral_attack'),
    ('watcher', 101, 'physical_damage'),
    ('ally', 110, 'physical_attributes_at_creation'),
    ('ally', 110, 'mental_attributes_at_creation'),
    ('ally', 111, 'karma_pool_initial'),
    ('ally', 111, 'karma_pool_maximum'),
]


class MitSSpiritBindingTests(unittest.TestCase):
    def test_exact_eleven_locations(self):
        for name, printed, pointer in ROWS:
            with self.subTest(name=name, page=printed, pointer=pointer):
                b = dict(path=f'entities/spirits/{name}.yml', pointer='/intrinsic/' + pointer)
                self.assertTrue(substantive_pointer(b, FIELD, SOURCE, dict(printed=printed, pdf=printed+1)))

    def test_wrong_source_page_path_class_mode_kind(self):
        for name, printed, pointer in ROWS:
            b = dict(path=f'entities/spirits/{name}.yml', pointer='/intrinsic/' + pointer)
            p = dict(printed=printed, pdf=printed+1)
            for key in SOURCE:
                with self.subTest(key=key, pointer=pointer):
                    self.assertFalse(substantive_pointer(b, FIELD, dict(SOURCE, **{key: None}), p))
            for bad in [dict(printed=printed-1, pdf=printed), dict(printed=printed, pdf=printed),
                        dict(printed=str(printed), pdf=printed+1), dict(printed=printed, pdf=float(printed+1))]:
                self.assertFalse(substantive_pointer(b, FIELD, SOURCE, bad))
            other = 'ally' if name == 'watcher' else 'watcher'
            self.assertFalse(substantive_pointer(dict(b, path=f'entities/spirits/{other}.yml'), FIELD, SOURCE, p))
            self.assertFalse(substantive_pointer(dict(b, path='entities/spirits/other.yml'), FIELD, SOURCE, p))
            self.assertFalse(substantive_pointer(dict(b, mode='sr3-accepted-core-equivalence/v1'), FIELD, SOURCE, p))
            self.assertFalse(substantive_pointer(b, dict(FIELD, kind='summary'), SOURCE, p))
            self.assertFalse(substantive_pointer(b, dict(FIELD, **{'class':'rule_procedure'}), SOURCE, p))

    def test_no_generic_intrinsic_or_prose_admission(self):
        for name, printed in [('watcher', 100), ('watcher', 101), ('ally', 110), ('ally', 111)]:
            for pointer in ('/intrinsic', '/intrinsic/', '/intrinsic/type', '/intrinsic/creation',
                            '/intrinsic/role', '/intrinsic/purpose', '/intrinsic/attributes', '/headline',
                            '/summary', '/intrinsic/karma_pool_maximum/extra'):
                self.assertFalse(substantive_pointer(dict(path=f'entities/spirits/{name}.yml', pointer=pointer), FIELD, SOURCE, dict(printed=printed, pdf=printed+1)))


if __name__ == '__main__':
    unittest.main()
