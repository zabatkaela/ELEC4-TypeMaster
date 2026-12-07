import unittest
from services.typing_engine import TypingEngine, TypingError


class TestTypingEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TypingEngine()

    def test_perfect(self):
        result = self.engine.score('hello world', 'hello world', 60)
        self.assertEqual(result['wpm'], 2.2)
        self.assertEqual(result['accuracy'], 100)

    def test_errors(self):
        result = self.engine.score('abc', 'aBx!', 12)
        self.assertEqual(result['errors'], {'b': 1, 'c': 1, '[extra]': 1})
        self.assertEqual(result['accuracy'], 25)
        self.assertEqual(result['wpm'], 1)
        self.assertEqual(result['gross_wpm'], 4)

    def test_empty(self):
        self.assertEqual(self.engine.score('abc', '', 15)['accuracy'], 0)

    def test_partial(self):
        self.assertEqual(self.engine.score('abc', 'ab', 15)['incorrect'], 0)

    def test_bad_time(self):
        for seconds in (0, -1, float('inf'), float('nan'), True, '30'):
            with self.subTest(seconds=seconds), self.assertRaises(TypingError):
                self.engine.score('abc', 'abc', seconds)

    def test_bad_text(self):
        with self.assertRaises(TypingError):
            self.engine.score('abc', None, 30)
        with self.assertRaises(TypingError):
            self.engine.score('abc', 'a' * 204, 30)

    def test_all_characters_incorrect(self):
        result = self.engine.score('abc', 'xyz', 15)
        self.assertEqual(result['errors'], {'a': 1, 'b': 1, 'c': 1})
        self.assertEqual(result['accuracy'], 0)
        self.assertEqual(result['incorrect'], 3)

    def test_repeated_incorrect_characters(self):
        result = self.engine.score('aaaa', 'bbbb', 15)
        self.assertEqual(result['errors'], {'a': 4})
        self.assertEqual(result['accuracy'], 0)
        self.assertEqual(result['incorrect'], 4)

    def test_decimal_rounding(self):
        result = self.engine.score('abc', 'abx', 7)
        self.assertEqual(result['wpm'], 3.43)
        self.assertEqual(result['gross_wpm'], 5.14)
        self.assertEqual(result['accuracy'], 66.67)

    def test_space_character_error(self):
        result = self.engine.score('a b', 'axb', 30)
        self.assertEqual(result['errors'], {' ': 1})
        self.assertEqual(result['correct'], 2)
        self.assertEqual(result['incorrect'], 1)