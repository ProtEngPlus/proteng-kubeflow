import unittest
from unittest import mock

from pkg.common.report import failureReporter, jobIdFromBody, parseBody


class ParseBodyTest(unittest.TestCase):
    def test_reads_an_object(self):
        self.assertEqual(parseBody('{"job_id": "abc"}'), {"job_id": "abc"})

    def test_empty_when_not_json(self):
        self.assertEqual(parseBody("not json at all"), {})

    def test_empty_when_not_an_object(self):
        self.assertEqual(parseBody("[1, 2, 3]"), {})


class JobIdFromBodyTest(unittest.TestCase):
    def test_reads_the_job_id(self):
        self.assertEqual(jobIdFromBody('{"job_id": "abc", "input": "M"}'), "abc")

    def test_empty_when_the_body_has_no_job_id(self):
        self.assertEqual(jobIdFromBody('{"input": "M"}'), "")

    def test_empty_when_the_job_id_is_null(self):
        self.assertEqual(jobIdFromBody('{"job_id": null}'), "")

    def test_empty_when_the_body_is_not_json(self):
        self.assertEqual(jobIdFromBody("not json at all"), "")


class FailureReporterTest(unittest.TestCase):
    def setUp(self):
        self.logger = mock.Mock()
        self.publishFailed = mock.Mock()
        self.report = failureReporter(self.publishFailed)

    def test_publishes_against_the_job_id_in_the_body(self):
        sent = self.report('{"job_id": "abc"}', "ValueError: boom", self.logger)
        self.assertTrue(sent)
        self.publishFailed.assert_called_once_with("abc", "ValueError: boom")

    def test_reports_nothing_without_a_job_id(self):
        sent = self.report("not json at all", "ValueError: boom", self.logger)
        self.assertFalse(sent)
        self.publishFailed.assert_not_called()
        self.logger.error.assert_called_once()

    def test_a_publish_that_fails_is_logged_not_raised(self):
        self.publishFailed.side_effect = OSError("down")
        sent = self.report('{"job_id": "abc"}', "ValueError: boom", self.logger)
        self.assertFalse(sent)
        self.logger.error.assert_called_once()


if __name__ == "__main__":
    unittest.main()
