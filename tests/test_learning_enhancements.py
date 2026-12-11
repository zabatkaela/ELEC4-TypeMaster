import csv
import io
import unittest
from services.coaching import coaching
from services.class_reports import monthly_csv


class TestLearningEnhancements(unittest.TestCase):
    def advice(self, count=2, accuracy=90, speed=40, errors=None, level='beginner'):
        return coaching({'count': count, 'average_accuracy': accuracy, 'average_wpm': speed},
                        errors or {}, {'level': level})

    def test_heatmap_combines_case_and_space(self):
        result = self.advice(errors={'e': 3, 'E': 4, ' ': 2, '[extra]': 9, '!': 4})
        keys = {k['label']: k for row in result['keyboard'] for k in row}
        self.assertEqual(len(keys), 27)
        self.assertEqual((keys['E']['count'], keys['E']['intensity']), (7, 3))
        self.assertEqual((keys['Space']['count'], keys['Space']['intensity']), (2, 1))
        self.assertEqual(keys['Q']['count'], 0)
        self.assertEqual(result['focus'], [{'key': 'E', 'count': 7}, {'key': 'Space', 'count': 2}])

    def test_accuracy_and_speed_guidance(self):
        self.assertIn('correct keystrokes', self.advice()['advice'])
        self.assertEqual(self.advice()['level'], 'beginner')
        self.assertIn('Build speed', self.advice(accuracy=98, speed=20)['advice'])
        self.assertEqual(self.advice(accuracy=98, speed=40)['level'], 'intermediate')
        self.assertEqual(self.advice(accuracy=98, speed=40, level='advanced')['level'], 'advanced')

    def test_empty_report(self):
        result = self.advice(0, None, None)
        self.assertFalse(result['has_attempts'])
        self.assertFalse(result['focus'])
        self.assertTrue(all(k['intensity'] == 0 for row in result['keyboard'] for k in row))

    def test_csv_safety_and_missing_values(self):
        row = {'rank': None, 'name': '=HYPERLINK("bad")', 'tests': 0, 'wpm': None,
               'accuracy': None, 'previous_wpm': 35, 'change_wpm': -5, 'trend': 'No tests'}
        text = monthly_csv({'month': '2026-12', 'students': [row]}, 'beginner', '30')
        self.assertTrue(text.startswith('\ufeff'))
        fields = list(csv.reader(io.StringIO(text.lstrip('\ufeff'))))
        self.assertEqual(fields[1][4], "'" + row['name'])
        self.assertEqual(fields[1][6], '')
        self.assertEqual(fields[1][9], '-5')
        self.assertEqual(fields[1][:3], ['2026-12', 'beginner', '30'])

    def test_csv_empty_class(self):
        rows = list(csv.reader(io.StringIO(monthly_csv({'month':'2026-12','students':[]},'beginner','30').lstrip('\ufeff'))))
        self.assertEqual(len(rows), 1)
