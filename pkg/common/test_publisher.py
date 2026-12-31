import importlib.util
import unittest
from unittest import mock

hasPika = importlib.util.find_spec("pika") is not None
if hasPika:
    from pkg.common import publisher


@unittest.skipUnless(hasPika, "pika is installed in the service venvs only")
class PublishDefaultExchangeTest(unittest.TestCase):
    def test_sends_a_persistent_message_to_a_durable_queue(self):
        channel = mock.Mock()
        connection = mock.Mock()
        connection.channel.return_value = channel
        with mock.patch.object(
            publisher.pika, "BlockingConnection", return_value=connection
        ):
            publisher.publishDefaultExchange(
                "amqp://guest:guest@localhost:5672/", "queue", "body"
            )

        channel.queue_declare.assert_called_once_with(queue="queue", durable=True)
        properties = channel.basic_publish.call_args.kwargs["properties"]
        self.assertEqual(
            properties.delivery_mode, publisher.pika.DeliveryMode.Persistent.value
        )
        connection.close.assert_called_once()


@unittest.skipUnless(hasPika, "pika is installed in the service venvs only")
class PublishWithRetryTest(unittest.TestCase):
    def test_retries_the_publish(self):
        publish = mock.Mock(side_effect=[OSError("down"), None])
        with mock.patch.object(publisher, "publishDefaultExchange", publish):
            with mock.patch("pkg.common.retry.time.sleep"):
                publisher.publishWithRetry("url", "queue", "body", budget=120)
        self.assertEqual(publish.call_count, 2)


if __name__ == "__main__":
    unittest.main()
