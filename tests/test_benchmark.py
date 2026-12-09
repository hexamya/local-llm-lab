import unittest
from benchmark import score, TASKS
class ScoreTests(unittest.TestCase):
    def test_integer(self):
        self.assertTrue(score('400','integer',400)); self.assertFalse(score('4000','integer',400))
    def test_json(self):
        self.assertTrue(score('{"priority":3,"name":"Atlas"}','json',{'name':'Atlas','priority':3})); self.assertFalse(score('invalid','json',{}))
    def test_exact(self):
        self.assertTrue(score('Yes.','exact','yes')); self.assertFalse(score('No','exact','yes'))
    def test_suite(self):
        self.assertEqual(len(TASKS), 20)
        self.assertEqual(len({task[0] for task in TASKS}), 20)
    def test_manual(self): self.assertIsNone(score('anything','manual',None))
