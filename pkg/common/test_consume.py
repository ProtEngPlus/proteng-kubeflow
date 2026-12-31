import unittest
from unittest import mock

from pkg.common.consume import consumeMessages


class FakeProcess:
    def __init__(self, message):
        self.message = message

    async def __aenter__(self):
        return self.message

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.message.acked = True
        else:
            self.message.rejected = True
            self.message.requeued = not self.message.redelivered
        return False


class FakeMessage:
    def __init__(self, body, redelivered=False):
        self.body = body.encode()
        self.redelivered = redelivered
        self.acked = False
        self.rejected = False
        self.requeued = False

    def process(self, requeue=False, reject_on_redelivered=False):
        return FakeProcess(self)


async def queueOf(*messages):
    for message in messages:
        yield message


class ConsumeMessagesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.logger = mock.Mock()
        self.report = mock.Mock(return_value=True)

    async def test_a_clean_message_reports_nothing(self):
        message = FakeMessage('{"job_id": "a"}')
        handle = mock.AsyncMock()
        await consumeMessages(queueOf(message), self.logger, handle, self.report)
        handle.assert_awaited_once_with('{"job_id": "a"}', self.logger)
        self.assertTrue(message.acked)
        self.report.assert_not_called()

    async def test_a_first_delivery_failure_is_left_to_the_requeue(self):
        message = FakeMessage('{"job_id": "a"}')
        handle = mock.AsyncMock(side_effect=ValueError("boom"))
        await consumeMessages(queueOf(message), self.logger, handle, self.report)
        self.assertTrue(message.requeued)
        self.report.assert_not_called()

    async def test_a_redelivered_failure_is_reported_once(self):
        message = FakeMessage('{"job_id": "a"}', redelivered=True)
        handle = mock.AsyncMock(side_effect=ValueError("boom"))
        await consumeMessages(queueOf(message), self.logger, handle, self.report)
        self.assertFalse(message.requeued)
        self.report.assert_called_once_with(
            '{"job_id": "a"}', "ValueError: boom", self.logger
        )

    async def test_keeps_consuming_after_a_failed_job(self):
        first = FakeMessage('{"job_id": "a"}')
        second = FakeMessage('{"job_id": "b"}')
        handle = mock.AsyncMock(side_effect=[ValueError("boom"), None])
        await consumeMessages(queueOf(first, second), self.logger, handle, self.report)
        self.assertEqual(handle.await_count, 2)
        self.assertTrue(second.acked)

    async def test_a_reporter_that_raises_does_not_stop_the_loop(self):
        first = FakeMessage('{"job_id": "a"}', redelivered=True)
        second = FakeMessage('{"job_id": "b"}')
        handle = mock.AsyncMock(side_effect=[ValueError("boom"), None])
        self.report.side_effect = OSError("broker down")
        await consumeMessages(queueOf(first, second), self.logger, handle, self.report)
        self.assertEqual(handle.await_count, 2)
        self.assertTrue(second.acked)


if __name__ == "__main__":
    unittest.main()
