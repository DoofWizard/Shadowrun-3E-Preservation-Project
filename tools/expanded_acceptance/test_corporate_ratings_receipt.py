"""Adversarial structural checks; synthetic fixtures are not source evidence."""
import copy
import unittest
from corporate_ratings_receipt import KEY, PATH, RECORD, transition, registrations, verify


class RatingsReceiptTests(unittest.TestCase):
    def setUp(self):
        self.before = {'other': {'id': 'unrelated'}}
        self.entry = {'record': RECORD, 'path': PATH, 'semantic_blob': 'x'}
        self.after = {**self.before, KEY: self.entry}
        self.live = {**self.after, 'new': {'id': 'other'}}

    def test_append(self):
        transition(self.before, self.after, self.live)

    def test_extra_historical_change(self):
        after = copy.deepcopy(self.after)
        after['other']['id'] = 'changed'
        with self.assertRaises(ValueError):
            transition(self.before, after, self.live)

    def test_changed_live_registration(self):
        live = copy.deepcopy(self.live)
        live[KEY]['semantic_blob'] = 'y'
        with self.assertRaises(ValueError):
            transition(self.before, self.after, live)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            transition(self.before, self.after, {**self.live, 'duplicate': [self.entry]})

    def test_path_alias_collision(self):
        with self.assertRaises(ValueError):
            transition(self.before, self.after, {**self.live, 'collision': {'record_path': PATH}})

    def test_preexisting_registration(self):
        before = {**self.before, 'old': self.entry}
        with self.assertRaises(ValueError):
            transition(before, {**before, KEY: self.entry}, self.live)

    def test_cycle(self):
        doc = {}
        doc['loop'] = doc
        with self.assertRaises(ValueError):
            registrations(doc)

    def test_wrong_archive_pin(self):
        with self.assertRaisesRegex(ValueError, 'ratings_archive_pin_mismatch'):
            verify(None, b'x', b'y', '0'*64, '0'*64)


if __name__ == '__main__':
    unittest.main()
