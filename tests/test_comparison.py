import unittest
from scripts.compare import compare

class TestComparison(unittest.TestCase):
    def test_identical_scoring_contract(self):
        report=compare()
        self.assertEqual(report['total'],9)
        self.assertEqual(report['engineered_passed'],9)
        self.assertEqual(report['baseline_passed'],3)
        self.assertEqual(sum(not row['baseline_pass'] for row in report['cases']),6)
