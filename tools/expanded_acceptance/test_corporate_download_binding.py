"""Positive and negative pointer admission tests, not acceptance evidence."""
import unittest
from corporate_download_binding import (
    SOURCE, RATINGS, EQUIPMENT, FOLIOS, RATING_POINTERS, EQUIPMENT_POINTERS,
    corporate_download_pointer,
)


class CorporateDownloadBindingTests(unittest.TestCase):
    def setUp(self):
        self.binding = {'path': RATINGS, 'pointer': '/megacorporate_attributes/Ares/Intelligence'}
        self.field = {'class': 'rule_exact', 'kind': 'row'}
        self.page = {'printed': 120, 'pdf': 126}

    def test_all_bounded_leaves(self):
        count = 0
        for path, cls, inventory in ((RATINGS, 'rule_exact', RATING_POINTERS),
                                     (EQUIPMENT, 'equipment_stat', EQUIPMENT_POINTERS)):
            for printed, pointers in inventory.items():
                for pointer in pointers:
                    with self.subTest(pointer=pointer):
                        self.assertTrue(corporate_download_pointer({'path': path, 'pointer': pointer},
                            {'class': cls, 'kind': 'row'}, SOURCE, {'printed': printed, 'pdf': FOLIOS[printed]}))
                        count += 1
        self.assertEqual(count, 287)

    def test_every_identity_member_is_required(self):
        for key in SOURCE:
            with self.subTest(key=key):
                self.assertFalse(corporate_download_pointer(self.binding, self.field,
                    {k: v for k, v in SOURCE.items() if k != key}, self.page))
                self.assertFalse(corporate_download_pointer(self.binding, self.field,
                    dict(SOURCE, **{key: 'incorrect'}), self.page))

    def test_wrong_folio_and_type(self):
        for page in ({'printed': 120, 'pdf': 125}, {'printed': 122, 'pdf': 128},
                     {'printed': '120', 'pdf': 126}, {'printed': 120, 'pdf': 126.0},
                     {'printed': 121, 'pdf': 127}, {'printed': True, 'pdf': 126}):
            self.assertFalse(corporate_download_pointer(self.binding, self.field, SOURCE, page))

    def test_wrong_path_class_kind_mode(self):
        for binding, field in ((dict(self.binding, path='rules/other.yml'), self.field),
            (dict(self.binding, mode='core_equivalence'), self.field),
            (self.binding, dict(self.field, kind='summary')),
            (self.binding, dict(self.field, **{'class': 'equipment_stat'}))):
            self.assertFalse(corporate_download_pointer(binding, field, SOURCE, self.page))

    def test_reject_nonleaf_and_unreviewed_paths(self):
        for pointer in ('/megacorporate_attributes', '/megacorporate_attributes/Ares',
                        '/megacorporate_attributes/Ares/Unknown', '/summary', '/headline',
                        '/megacorporate_attributes/Ares/Intelligence/0', '/corporate_attributes/definitions'):
            self.assertFalse(corporate_download_pointer(dict(self.binding, pointer=pointer), self.field, SOURCE, self.page))
        for pointer in ('/entities/0/stats/cost', '/entities/4/stats', '/entities/01/stats/mpcp',
                        '/entities/2/versions/rating_6/cost', '/entities/4/stats/unknown'):
            self.assertFalse(corporate_download_pointer({'path': EQUIPMENT, 'pointer': pointer},
                {'class': 'equipment_stat', 'kind': 'row'}, SOURCE, {'printed': 132, 'pdf': 138}))

    def test_malformed(self):
        for args in ((None, self.field, SOURCE, self.page), (self.binding, None, SOURCE, self.page),
                     (self.binding, self.field, None, self.page), (self.binding, self.field, SOURCE, None),
                     (dict(self.binding, pointer=[]), self.field, SOURCE, self.page)):
            self.assertFalse(corporate_download_pointer(*args))


if __name__ == '__main__':
    unittest.main()
