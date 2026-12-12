import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openai.types.responses import ResponseUsage

from src.judge import (
    DATASET_REVISION, Judgment, build_judge_prompt, calculate_cost, load_judge_cases,
)


class JudgeTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        rubric_path = Path(temporary_directory.name) / "rubric.md"
        rubric_path.write_text("Score correctness and clarity.\n## Review process\nCompare setups.")
        rubric = patch("src.judge.RUBRIC_PATH", rubric_path)
        rubric.start()
        self.addCleanup(rubric.stop)

        self.case_id = "example__project-1"
        self.case = {
            "instance_id": self.case_id,
            "problem_statement": "Incorrect output\r\nfor nested models.",
            "patch": "- block = 1\n+ block = right",
            "source_context": "File: example.py\n1: block = 1",
        }
        dataset = patch("src.judge.load_dataset", return_value=[self.case])
        self.dataset = dataset.start()
        self.addCleanup(dataset.stop)
        load_judge_cases.cache_clear()
        self.addCleanup(load_judge_cases.cache_clear)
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
        self.usage = {
            "input_tokens": 6000,
            "input_tokens_details": {"cached_tokens": 2000, "cache_write_tokens": 1000},
            "output_tokens": 1000,
            "output_tokens_details": {"reasoning_tokens": 800},
            "total_tokens": 7000,
        }

    def test_prompt_uses_evidence_without_trajectory_or_condition(self):
        prompt = build_judge_prompt(self.run, self.case)
        for value in ("The block is overwritten.", "block = right", "Incorrect output"):
            self.assertIn(value, prompt)
        for value in ("SECRET_SETUP_LABEL", "with-tree", "Compare setups.", "File: example.py", "pre_fix_source"):
            self.assertNotIn(value, prompt)

    def test_loads_only_issue_and_diff_from_pinned_dataset_once(self):
        first = load_judge_cases()
        self.assertEqual(first, {self.case_id: {
            field: self.case[field] for field in ("instance_id", "problem_statement", "patch")
        }})
        self.assertIs(load_judge_cases(), first)
        self.dataset.assert_called_once_with(
            "SWE-bench/SWE-bench_Verified", revision=DATASET_REVISION, split="test",
        )

    def test_rejects_missing_reference_evidence(self):
        for field in ("problem_statement", "patch"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                build_judge_prompt(self.run, {**self.case, field: ""})

    def test_source_context_is_not_required_or_sent(self):
        expected = build_judge_prompt(self.run, self.case)
        del self.case["source_context"]
        self.assertEqual(build_judge_prompt(self.run, self.case), expected)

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

    def test_long_context_cost_and_reasoning_tokens_are_not_double_counted(self):
        usage = ResponseUsage.model_validate({
            **self.usage, "input_tokens": 300000, "total_tokens": 301000,
        })
        self.assertAlmostEqual(calculate_cost(usage), 4.8336)

    def test_rejects_case_from_a_different_bug(self):
        self.case["problem_statement"] = "An unrelated bug"
        with self.assertRaisesRegex(ValueError, "does not match"):
            build_judge_prompt(self.run, self.case)

    def test_missing_diagnosis_cannot_be_scored(self):
        self.run["info"] = {"exit_status": "LimitsExceeded", "submission": "Unfinished draft"}
        with self.assertRaisesRegex(ValueError, "No completed diagnosis"):
            build_judge_prompt(self.run, self.case)


if __name__ == "__main__":
    unittest.main()
