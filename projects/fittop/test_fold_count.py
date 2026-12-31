import unittest

from src.service.fold_count import foldCountError


class FoldCountErrorTest(unittest.TestCase):
    def test_enough_lab_sequences_and_batches(self):
        self.assertEqual(foldCountError(29, [24, 32]), "")

    def test_two_lab_sequences_are_enough(self):
        self.assertEqual(foldCountError(2, [24]), "")

    def test_one_lab_sequence(self):
        reason = foldCountError(1, [24])
        self.assertIn("at least 2 lab sequences", reason)
        self.assertIn("but 1 were sent", reason)

    def test_no_lab_sequence(self):
        self.assertNotEqual(foldCountError(0, [24]), "")

    def test_training_batch_size_of_one(self):
        reason = foldCountError(29, [1, 24])
        self.assertIn("training batch size to be at least 2", reason)
        self.assertIn("smallest is 1", reason)

    def test_no_training_batch_size(self):
        self.assertNotEqual(foldCountError(29, []), "")


if __name__ == "__main__":
    unittest.main()
