import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from openai import OpenAI
from openai.types.responses import ResponseUsage

from src.run_paths import get_case_directory, get_diagnosis_path, get_judgment_path
from src.judge import DEFAULT_MODEL, Judgment, build_judge_prompt, calculate_cost, main


class JudgeTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        folder = Path(temporary_directory.name)
        self.rubric_path = folder / "rubric.md"
        for target, value in (
            ("src.run_paths.RUNS_ROOT", folder / "runs"),
            ("src.judge.RUBRIC_PATH", self.rubric_path),
        ):
            replacement = patch(target, value)
            replacement.start()
            self.addCleanup(replacement.stop)
        credentials = patch.dict("os.environ", {
            "OPENAI_JUDGE_API_KEY": "test-judge-key", "OPENAI_API_KEY": "diagnosis-key",
        })
        credentials.start()
        self.addCleanup(credentials.stop)

        self.case_id = "example__project-1"
        self.case_path = get_case_directory(self.case_id) / "evaluation/reference.json"
        self.run_path = get_diagnosis_path(self.case_id, "with-tree", 2)
        self.output_path = get_judgment_path(self.case_id, "with-tree", 2, DEFAULT_MODEL)
        self.case = {
            "instance_id": self.case_id,
            "repo": "example/project",
            "base_commit": "abc123",
            "dataset_revision": "revision1",
            "problem_statement": "Incorrect output\r\nfor nested models.",
            "patch": "- block = 1\n+ block = right",
            "source_context": "File: example.py\n1: block = 1",
        }
        self.run = {
            "info": {"exit_status": "Submitted", "submission": "The block is overwritten."},
            "messages": [{
                "role": "user",
                "content": "Incorrect output\nfor nested models.\nRepository overview:\nSECRET_SETUP_LABEL",
            }],
        }
        self.judgment = {
            "correctness": {"score": "Yes", "reason": "Supported by the fix."},
            "clarity": {"score": None, "reason": "Insufficient explanation."},
        }
        self.response = {
            "id": "resp_test",
            "object": "response",
            "created_at": 0,
            "status": "completed",
            "model": DEFAULT_MODEL,
            "service_tier": "default",
            "output": [{
                "id": "msg_test", "type": "message", "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": json.dumps(self.judgment), "annotations": []}],
            }],
            "usage": {
                "input_tokens": 6000,
                "input_tokens_details": {"cached_tokens": 2000, "cache_write_tokens": 1000},
                "output_tokens": 1000,
                "output_tokens_details": {"reasoning_tokens": 800},
                "total_tokens": 7000,
            },
        }
        self.requests = []
        self.case_path.parent.mkdir(parents=True)
        self.run_path.parent.mkdir(parents=True)
        self.case_path.write_text(json.dumps(self.case))
        self.run_path.write_text(json.dumps(self.run))
        self.rubric_path.write_text("Score correctness and clarity.\n## Review process\nCompare setups.")

    def mock_sdk_client(self, response_json, status_code=200):
        """Exercise the real SDK with an in-memory HTTP transport."""
        def respond(request):
            self.requests.append(request)
            return httpx.Response(status_code, json=response_json)

        def create_client(**arguments):
            arguments["http_client"] = httpx.Client(transport=httpx.MockTransport(respond))
            return OpenAI(**arguments)

        return patch("src.judge.OpenAI", side_effect=create_client)

    def run_main(self, *extra_arguments):
        arguments = ["src.judge", self.case_id, "with-tree", "--repetition", "2", *extra_arguments]
        with patch("sys.argv", arguments), patch("sys.stdout", new_callable=io.StringIO) as output:
            main()
        return output.getvalue()

    def test_prompt_uses_evidence_without_trajectory_or_condition(self):
        prompt = build_judge_prompt(self.run, self.case)
        for value in ("The block is overwritten.", "block = right", "File: example.py"):
            self.assertIn(value, prompt)
        for value in ("SECRET_SETUP_LABEL", "with-tree", "Compare setups."):
            self.assertNotIn(value, prompt)

    def test_rejects_case_from_a_different_bug_before_calling_openai(self):
        self.case["problem_statement"] = "An unrelated bug"
        self.case_path.write_text(json.dumps(self.case))
        with self.mock_sdk_client(self.response), self.assertRaisesRegex(ValueError, "does not match"):
            self.run_main()
        self.assertEqual(self.requests, [])

    def test_rejects_reference_from_a_different_case_directory(self):
        self.case["instance_id"] = "example__project-2"
        self.case_path.write_text(json.dumps(self.case))
        with self.mock_sdk_client(self.response), self.assertRaisesRegex(ValueError, "case ID"):
            self.run_main()
        self.assertEqual(self.requests, [])

    def test_rejects_missing_reference_evidence(self):
        self.case["source_context"] = ""
        with self.assertRaisesRegex(ValueError, "source_context"):
            build_judge_prompt(self.run, self.case)

    def test_accepts_unscored_criterion_with_a_reason(self):
        self.assertEqual(Judgment.model_validate_json(json.dumps(self.judgment)).model_dump(), self.judgment)

    def test_rejects_unusable_scores_and_reasons(self):
        invalid_assessments = [
            {"score": True, "reason": "Boolean is not a rubric score."},
            {"score": 5, "reason": "Numeric is not a rubric score."},
            {"score": "Maybe", "reason": "Unrecognized score."},
            {"score": "Yes", "reason": " "},
            {"score": None},
            {"score": "No", "reason": "Reason", "extra": "unexpected"},
        ]
        for assessment in invalid_assessments:
            with self.subTest(assessment=assessment), self.assertRaises(ValueError):
                Judgment.model_validate_json(json.dumps({**self.judgment, "correctness": assessment}))

    def test_cli_saves_scores_usage_cost_and_medium_reasoning_without_repeat_request(self):
        with self.mock_sdk_client(self.response):
            self.run_main()
            original_result = self.output_path.read_text()
            with self.assertRaises(FileExistsError):
                self.run_main()
        self.assertEqual(self.output_path.read_text(), original_result)
        self.assertEqual(len(self.requests), 1)
        result = json.loads(original_result)
        self.assertEqual(result["judgment"], self.judgment)
        self.assertEqual(result["output_id"], f"{self.case_id}/with-tree/run-2")
        self.assertEqual(result["metadata"]["usage"]["total_tokens"], 7000)
        self.assertEqual(result["metadata"]["model_version"], DEFAULT_MODEL)
        self.assertEqual(result["metadata"]["response_id"], "resp_test")
        self.assertAlmostEqual(result["metadata"]["cost_usd"], 0.0748)
        self.assertEqual(result["metadata"]["condition"], "with-tree")
        self.assertEqual(result["metadata"]["repetition"], 2)
        self.assertNotIn("test-judge-key", original_result)
        self.assertNotIn("diagnosis-key", original_result)
        self.assertEqual(self.requests[0].headers["authorization"], "Bearer test-judge-key")
        request_body = json.loads(self.requests[0].content)
        self.assertNotIn(b"with-tree", self.requests[0].content)
        self.assertNotIn(b"test-judge-key", self.requests[0].content)
        self.assertEqual(request_body["model"], DEFAULT_MODEL)
        self.assertEqual(request_body["reasoning"], {"effort": "medium"})
        self.assertEqual(request_body["max_output_tokens"], 8192)
        self.assertEqual(request_body["service_tier"], "default")
        self.assertFalse(request_body["store"])
        self.assertTrue(request_body["text"]["format"]["strict"])
        self.assertEqual(request_body["text"]["format"]["schema"]["required"], [
            "correctness", "clarity",
        ])

    def test_missing_judge_key_never_falls_back_to_diagnosis_key(self):
        with (
            patch.dict("os.environ", {"OPENAI_JUDGE_API_KEY": ""}),
            patch("src.judge.dotenv_values", return_value={"OPENAI_API_KEY": "diagnosis-key"}),
            self.mock_sdk_client(self.response),
            self.assertRaisesRegex(ValueError, "OPENAI_JUDGE_API_KEY"),
        ):
            self.run_main()
        self.assertEqual(self.requests, [])

    def test_long_context_cost_and_reasoning_tokens_are_not_double_counted(self):
        usage = ResponseUsage.model_validate({
            **self.response["usage"], "input_tokens": 300000, "total_tokens": 301000,
        })
        self.assertAlmostEqual(calculate_cost(usage), 4.8336)

    def test_quota_error_does_not_retry_or_expose_api_body(self):
        error = {"error": {"code": "rate_limit_exceeded", "message": "test-judge-key"}}
        with self.mock_sdk_client(error, status_code=429):
            with self.assertRaisesRegex(RuntimeError, "quota reached") as raised:
                self.run_main()
        self.assertEqual(len(self.requests), 1)
        self.assertNotIn("test-judge-key", str(raised.exception))
        self.assertFalse(self.output_path.exists())

    def test_rejects_blocked_or_incomplete_responses_without_followup_requests(self):
        for response in (
            {**self.response, "output": []},
            {**self.response, "status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}},
            {**self.response, "status": "failed"},
        ):
            with self.subTest(response=response), self.mock_sdk_client(response):
                self.requests.clear()
                with self.assertRaisesRegex(RuntimeError, "blocked or incomplete"):
                    self.run_main()
                self.assertEqual(len(self.requests), 1)
                self.assertFalse(self.output_path.exists())

    def test_missing_diagnosis_stops_without_api_call_or_assessment(self):
        self.run["info"] = {"exit_status": "LimitsExceeded", "submission": "Unfinished draft"}
        self.run_path.write_text(json.dumps(self.run))
        with self.mock_sdk_client(self.response), self.assertRaisesRegex(ValueError, "No completed diagnosis"):
            self.run_main()
        self.assertEqual(self.requests, [])
        self.assertFalse(self.output_path.exists())

    def test_existing_assessment_is_never_overwritten(self):
        self.output_path.parent.mkdir(parents=True)
        self.output_path.write_text("Original assessment")
        with self.mock_sdk_client(self.response), self.assertRaises(FileExistsError):
            self.run_main()
        self.assertEqual(self.requests, [])
        self.assertEqual(self.output_path.read_text(), "Original assessment")

    def test_dry_run_prints_prompt_without_api_call_or_file_changes(self):
        with self.mock_sdk_client(self.response):
            preview = self.run_main("--dry-run")
            self.assertFalse(self.output_path.exists())
            self.output_path.parent.mkdir(parents=True)
            self.output_path.write_text("Original assessment")
            self.assertEqual(self.run_main("--dry-run"), preview)
        self.assertIn("The block is overwritten.", preview)
        self.assertEqual(self.requests, [])
        self.assertEqual(self.output_path.read_text(), "Original assessment")

    def test_malformed_scores_are_not_saved(self):
        self.response["output"][0]["content"][0]["text"] = "{}"
        with self.mock_sdk_client(self.response), self.assertRaises(ValueError):
            self.run_main()
        self.assertEqual(len(self.requests), 1)
        self.assertFalse(self.output_path.exists())


if __name__ == "__main__":
    unittest.main()
