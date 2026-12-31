import unittest

from pkg.common.errors import describeError


class DescribeErrorTest(unittest.TestCase):
    def test_keeps_type_of_an_error_whose_text_is_only_a_value(self):
        self.assertEqual(describeError(KeyError(0)), "KeyError: 0")

    def test_keeps_message(self):
        self.assertEqual(
            describeError(ValueError("no sequence found")),
            "ValueError: no sequence found",
        )

    def test_type_alone_when_there_is_no_message(self):
        self.assertEqual(describeError(TimeoutError()), "TimeoutError")


if __name__ == "__main__":
    unittest.main()
