import unittest
from unittest import mock

from pkg.common import retry


class RetrySecondsTest(unittest.TestCase):
    def test_default_when_unset(self):
        with mock.patch.dict(retry.os.environ, {}, clear=True):
            self.assertEqual(retry.retrySeconds(), retry.DEFAULT_RETRY_SECONDS)

    def test_reads_the_env(self):
        with mock.patch.dict(retry.os.environ, {"PUBLISH_RETRY_SECONDS": "30"}):
            self.assertEqual(retry.retrySeconds(), 30)

    def test_default_when_not_a_number(self):
        with mock.patch.dict(retry.os.environ, {"PUBLISH_RETRY_SECONDS": "soon"}):
            self.assertEqual(retry.retrySeconds(), retry.DEFAULT_RETRY_SECONDS)


class NextDelayTest(unittest.TestCase):
    def test_stays_inside_the_jitter_window(self):
        for delay in (2, 4, 8, 16, 32):
            for _ in range(50):
                waited = retry.nextDelay(delay)
                self.assertGreaterEqual(waited, delay / 2)
                self.assertLessEqual(waited, delay)


class CallWithRetryTest(unittest.TestCase):
    def setUp(self):
        self.slept = []
        patched = mock.patch.object(retry.time, "sleep", self.slept.append)
        patched.start()
        self.addCleanup(patched.stop)

    def test_one_attempt_when_it_works(self):
        action = mock.Mock(return_value="sent")
        self.assertEqual(retry.callWithRetry(action, "publishing", budget=120), "sent")
        action.assert_called_once_with()
        self.assertEqual(self.slept, [])

    def test_retries_until_it_works(self):
        action = mock.Mock(side_effect=[OSError("down"), OSError("down"), "sent"])
        self.assertEqual(retry.callWithRetry(action, "publishing", budget=120), "sent")
        self.assertEqual(action.call_count, 3)
        self.assertEqual(len(self.slept), 2)

    def test_raises_the_last_error_when_the_budget_runs_out(self):
        action = mock.Mock(side_effect=OSError("down"))
        with self.assertRaises(OSError):
            retry.callWithRetry(action, "publishing", budget=20)
        self.assertGreater(action.call_count, 1)

    def test_never_waits_longer_than_the_budget(self):
        action = mock.Mock(side_effect=OSError("down"))
        with self.assertRaises(OSError):
            retry.callWithRetry(action, "publishing", budget=20)
        self.assertLessEqual(sum(self.slept), 20)

    def test_a_budget_of_zero_tries_once(self):
        action = mock.Mock(side_effect=OSError("down"))
        with self.assertRaises(OSError):
            retry.callWithRetry(action, "publishing", budget=0)
        self.assertEqual(action.call_count, 1)
        self.assertEqual(self.slept, [])

    def test_the_budget_comes_from_the_env_when_not_given(self):
        action = mock.Mock(side_effect=OSError("down"))
        with mock.patch.dict(retry.os.environ, {"PUBLISH_RETRY_SECONDS": "0"}):
            with self.assertRaises(OSError):
                retry.callWithRetry(action, "publishing")
        self.assertEqual(action.call_count, 1)


if __name__ == "__main__":
    unittest.main()
