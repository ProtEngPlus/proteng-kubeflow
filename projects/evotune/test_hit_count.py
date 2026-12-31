import unittest

from src.service.hit_count import hitCountError


class HitCountErrorTest(unittest.TestCase):
    def test_training_set_fills_every_fold(self):
        self.assertEqual(hitCountError(2, 3, 2), "")

    def test_training_set_smaller_than_the_fold_count(self):
        reason = hitCountError(2, 2, 1)
        self.assertIn("at least 3 selected hits", reason)
        self.assertIn("training set of 1", reason)

    def test_two_hits_against_three_folds(self):
        self.assertNotEqual(hitCountError(3, 2, 1), "")

    def test_no_fold_count_leaves_the_job_alone(self):
        self.assertEqual(hitCountError(None, 1, 0), "")

    def test_a_fold_count_below_two_leaves_the_job_alone(self):
        self.assertEqual(hitCountError(1, 1, 0), "")
