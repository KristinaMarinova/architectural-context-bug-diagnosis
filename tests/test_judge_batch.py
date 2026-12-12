import io
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.judge import DEFAULT_MODEL, GENERATION_CONFIG, build_judge_request
from src.judge_batch import collect, create_judge_client, main, prepare_requests, submit


class CachedBatchTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.evidence = {"bug_report": "Bug report", "pre_fix_source": "Original source",
                         "reference_fix": "Developer fix", "diagnosis": "First diagnosis"}

    def build_request(self):
        return build_judge_request("Rubric\nReview materials (JSON data):\n" + json.dumps(self.evidence))

    def test_only_shared_evidence_is_cached_and_diagnoses_remain_independent(self):
        original_config = deepcopy(GENERATION_CONFIG)
        first = self.build_request()
        self.evidence["diagnosis"] = "Different diagnosis"
        second = self.build_request()
        first_blocks = first["input"][1]["content"]
        second_blocks = second["input"][1]["content"]
        self.assertEqual(first_blocks[0], second_blocks[0])
        self.assertNotEqual(first_blocks[1], second_blocks[1])
        self.assertEqual(first_blocks[0]["prompt_cache_breakpoint"], {"mode": "explicit"})
        self.assertNotIn("prompt_cache_breakpoint", first_blocks[1])
        self.assertNotIn("diagnosis", first_blocks[0]["text"])
        self.assertNotIn("First diagnosis", json.dumps(second))
        for value in ("Bug report", "Developer fix", "Rubric"):
            self.assertIn(value, first_blocks[0]["text"])
        self.assertNotIn("Original source", json.dumps(first))
        self.assertNotIn("pre_fix_source", json.dumps(first))
        self.assertEqual(first["prompt_cache_options"], {"mode": "explicit", "ttl": "30m"})
        self.assertEqual(first["model"], DEFAULT_MODEL)
        self.assertEqual(first["reasoning"], {"effort": "medium"})
        self.assertEqual(first["max_output_tokens"], 8192)
        self.assertNotIn("service_tier", first)
        self.assertFalse(first["store"])
        self.assertTrue(first["text"]["format"]["strict"])
        self.assertEqual(first["text"]["format"]["schema"]["required"], [
            "correctness", "clarity",
        ])
        self.assertNotIn("previous_response_id", first)
        self.assertEqual(GENERATION_CONFIG, original_config)

    def test_client_uses_project_file_key_instead_of_shell_environment(self):
        (self.directory / ".env").write_text("OPENAI_API_KEY=project-test-key\n")
        with patch("src.judge_batch.PROJECT_ROOT", self.directory), patch.dict(
            "os.environ", {"OPENAI_API_KEY": "unrelated-shell-key"}
        ), patch("src.judge_batch.OpenAI") as client:
            create_judge_client()
        self.assertEqual(client.call_args.kwargs["api_key"], "project-test-key")
        self.assertEqual(client.call_args.kwargs["max_retries"], 0)

    def test_prepare_keeps_official_cases_directly_under_judge_results(self):
        request = {"custom_id": "example/baseline/run-1"}
        arguments = ["judge_batch", "prepare", "all", "--label", "test"]
        with patch("sys.argv", arguments), patch(
            "src.judge_batch.PROJECT_ROOT", self.directory
        ), patch("src.judge_batch.prepare_requests", return_value=[request]), patch(
            "src.judge_batch.create_judge_client"
        ) as client, patch("sys.stdout", new_callable=io.StringIO):
            main()
        saved = self.directory / "judgeResults/requests.jsonl"
        self.assertEqual(json.loads(saved.read_text()), request)
        client.assert_not_called()
        self.assertFalse((self.directory / "judgeResults/test").exists())

    def test_status_rejects_mismatched_batch_before_using_a_key(self):
        directory = self.directory / "judgeResults"
        directory.mkdir()
        state = {"case_id": "all", "label": "official"}
        for field, value in (("case_id", "example"), ("label", "different")):
            (directory / "state.json").write_text(json.dumps({**state, field: value}))
            with self.subTest(field=field), patch("sys.argv", [
                "judge_batch", "status", "all", "--label", "official",
            ]), patch("src.judge_batch.PROJECT_ROOT", self.directory), patch(
                "src.judge_batch.create_judge_client"
            ) as client:
                with self.assertRaisesRegex(ValueError, "does not match"):
                    main()
                client.assert_not_called()

    def test_all_cases_include_each_submitted_diagnosis_once(self):
        cases = [{"instance_id": "scikit-learn__scikit-learn-26194"}, {"instance_id": "example__two"}]
        case_list = self.directory / "docs/evaluation/cases.json"
        case_list.parent.mkdir(parents=True)
        case_list.write_text(json.dumps(cases))
        references = {
            case["instance_id"]: {
                "instance_id": case["instance_id"],
                "problem_statement": f"Bug in {case['instance_id']}",
                "patch": f"Fix for {case['instance_id']}",
            }
            for case in cases
        }
        for case in cases:
            folder = self.directory / "runs" / case["instance_id"]
            for condition in ("baseline", "with-tree"):
                (folder / "diagnoses" / condition).mkdir(parents=True)
                for repetition in (1, 2, 3):
                    submitted = repetition != 3
                    run = {
                        "info": {"exit_status": "Submitted" if submitted else "LimitsExceeded",
                                 "submission": "Diagnosis" if submitted else ""},
                        "messages": [{"role": "user", "content": references[case["instance_id"]]["problem_statement"]}],
                    }
                    (folder / "diagnoses" / condition / f"run-{repetition}.json").write_text(json.dumps(run))
        with patch("src.judge_batch.PROJECT_ROOT", self.directory), patch(
            "src.run_paths.RUNS_ROOT", self.directory / "runs"
        ), patch("src.judge_batch.load_judge_cases", return_value=references):
            requests = prepare_requests("all", "test-batch")
        self.assertEqual(len(requests), 8)
        self.assertEqual(len({item["custom_id"] for item in requests}), 8)
        self.assertEqual({item["custom_id"].split("/")[0] for item in requests}, {case["instance_id"] for case in cases})
        self.assertTrue(all(not item["custom_id"].endswith("run-3") for item in requests))
        keys_by_case = {}
        for item in requests:
            case_id = item["custom_id"].split("/")[0]
            cache_key = item["body"]["prompt_cache_key"]
            evidence = item["body"]["input"][1]["content"][0]["text"]
            self.assertIn(references[case_id]["problem_statement"], evidence)
            self.assertIn(references[case_id]["patch"], evidence)
            self.assertLessEqual(len(cache_key), 64)
            self.assertEqual(keys_by_case.setdefault(case_id, cache_key), cache_key)
        self.assertEqual(len(set(keys_by_case.values())), len(cases))

    def test_missing_or_blank_key_never_falls_back(self):
        for values in ({}, {"OPENAI_API_KEY": None}, {"OPENAI_API_KEY": ""}, {"OPENAI_API_KEY": "   "}):
            with self.subTest(values=values), patch(
                "src.judge_batch.dotenv_values", return_value=values
            ), patch.dict("os.environ", {"OPENAI_API_KEY": "unrelated-shell-key"}), patch(
                "src.judge_batch.OpenAI"
            ) as client:
                with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                    create_judge_client()
                client.assert_not_called()

    def test_existing_submission_state_prevents_duplicate_batch(self):
        (self.directory / "state.json").write_text('{"status": "creating_batch"}')
        client = Mock()
        with self.assertRaises(FileExistsError):
            submit(client, self.directory, [], "example", "test")
        client.batches.create.assert_not_called()
        client.files.create.assert_not_called()

    def test_submission_saves_state_without_a_label_folder(self):
        client = Mock()
        client.files.create.return_value = SimpleNamespace(id="file-test")
        client.batches.create.return_value = SimpleNamespace(
            id="batch-test", status="validating", model_dump=lambda **kwargs: {"status": "validating"},
        )
        with patch("sys.argv", [
            "judge_batch", "submit", "all", "--label", "official",
        ]), patch("src.judge_batch.PROJECT_ROOT", self.directory), patch(
            "src.judge_batch.prepare_requests", return_value=[{"custom_id": "example/baseline/run-1"}]
        ), patch("src.judge_batch.create_judge_client") as create_client, patch(
            "sys.stdout", new_callable=io.StringIO
        ):
            create_client.return_value.__enter__.return_value = client
            main()
        create_client.assert_called_once_with()
        state = json.loads((self.directory / "judgeResults/state.json").read_text())
        self.assertEqual(state["case_id"], "all")
        self.assertEqual(state["planned_requests"], 1)
        self.assertEqual(state["label"], "official")
        self.assertFalse((self.directory / "judgeResults/official").exists())

    def test_collection_matches_ids_and_prices_cached_tokens_at_batch_rates(self):
        ids = ["example/baseline/run-1", "example/with-tree/run-1"]
        requests = [{"custom_id": output_id, "body": self.build_request()} for output_id in ids]
        (self.directory / "requests.jsonl").write_text("\n".join(map(json.dumps, requests)))
        (self.directory / "state.json").write_text(json.dumps({
            "case_id": "example", "batch_id": "batch-test",
        }))
        judgment = {"correctness": {"score": "Yes", "reason": "Evidence matches."},
                    "clarity": {"score": "Yes", "reason": "Clear explanation."}}
        response = {
            "id": "resp-test", "object": "response", "created_at": 0, "status": "completed",
            "model": DEFAULT_MODEL, "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
            "output": [{"id": "msg-test", "type": "message", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": json.dumps(judgment), "annotations": []}]}],
            "usage": {"input_tokens": 6000, "input_tokens_details": {"cached_tokens": 2000, "cache_write_tokens": 1000},
                      "output_tokens": 1000, "output_tokens_details": {"reasoning_tokens": 800}, "total_tokens": 7000},
        }
        records = [{"custom_id": ids[1], "response": {"status_code": 200, "body": response}},
                   {"custom_id": ids[0], "response": {"status_code": 200, "body": {**response, "status": "incomplete", "output": []}}}]
        client = Mock()
        batch = SimpleNamespace(status="completed", id="batch-test", output_file_id="output-test", error_file_id=None,
                                request_counts=None, model_dump=lambda **kwargs: {"status": "completed"})
        client.batches.retrieve.return_value = batch
        client.files.content.return_value = SimpleNamespace(text="\n".join(map(json.dumps, records)))
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            collect(client, self.directory)
        summary = json.loads((self.directory / "costs.json").read_text())
        self.assertEqual(summary["scored"], 1)
        self.assertEqual(summary["unknown_cost_attempts"], 0)
        self.assertAlmostEqual(summary["estimated_cost_usd"], .0748)
        self.assertNotIn("correctness", json.dumps(summary))
        self.assertNotIn("Evidence matches", output.getvalue())
        result = json.loads((self.directory / "example/with-tree/run-1.json").read_text())
        self.assertEqual(result["output_id"], ids[1])
        self.assertEqual(result["judgment"], judgment)
        self.assertAlmostEqual(result["metadata"]["cost_usd"], .0374)


if __name__ == "__main__":
    unittest.main()
