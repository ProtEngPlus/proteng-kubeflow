import pickle as pkl
import sys
import unittest
from unittest import mock

sys.path.append("../../")

import numpy as np
from src.service import top_model_utils as tmu


def fakeGetReps(seqs, params=None, mlstm_size=64):
    # jax_unirep reads a batch of mixed lengths by position, so copy that here
    if isinstance(seqs, str):
        seqs = [seqs]
    picked = [seqs[i] for i in range(len(seqs))]
    return np.zeros((len(picked), 4)), None, None


class LoadSeqsTest(unittest.TestCase):
    def test_keeps_every_sequence_of_mixed_lengths_in_order(self):
        sequences = ["M" * (5 + index % 4) + "TND" for index in range(29)]
        scores = [round(0.1 * index, 4) for index in range(29)]
        data = tmu.formatData(len(sequences), sequences, scores)

        with mock.patch.object(tmu, "get_reps", fakeGetReps), mock.patch.object(
            tmu, "downloadFromBucket", return_value=pkl.dumps([None, {}])
        ):
            out = tmu.loadSeqs(data, "evotune", "model.pkl")

        self.assertEqual(list(out.sequence), sequences)
        self.assertEqual([round(value, 4) for value in out.fitness], scores)


if __name__ == "__main__":
    unittest.main()
