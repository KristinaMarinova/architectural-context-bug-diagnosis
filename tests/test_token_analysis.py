import unittest

from docs.evaluation.analysis.token_analysis import read_call_usage


class TokenUsageTests(unittest.TestCase):
    def test_reads_normal_response_usage(self):
        usage = {"input_tokens": 10, "output_tokens": 4}
        self.assertEqual(read_call_usage({"usage": usage}), usage)

    def test_reads_usage_inside_formatting_error(self):
        usage = {"input_tokens": 20, "output_tokens": 8}
        message = {"extra": {"response": {"usage": usage}}}
        self.assertEqual(read_call_usage(message), usage)

    def test_prefers_normal_record_without_combining_sources(self):
        usage = {"input_tokens": 10, "output_tokens": 4}
        message = {
            "usage": usage,
            "extra": {"response": {"usage": {"input_tokens": 99}}},
        }
        self.assertEqual(read_call_usage(message), usage)

    def test_empty_normal_record_uses_nested_usage(self):
        usage = {"input_tokens": 20, "output_tokens": 8}
        message = {"usage": {}, "extra": {"response": {"usage": usage}}}
        self.assertEqual(read_call_usage(message), usage)

    def test_missing_usage_is_not_a_zero_token_record(self):
        for message in ({}, {"extra": {"response": {}}}):
            with self.subTest(message=message):
                self.assertIsNone(read_call_usage(message))


if __name__ == "__main__":
    unittest.main()
