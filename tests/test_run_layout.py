import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.baseline import run_diagnosis
from src.run_paths import get_diagnosis_path
from src.cases.load_case import DATASET_REVISION, load_case


class RunLayoutTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.folder = Path(temporary_directory.name)
        runs_root = patch("src.run_paths.RUNS_ROOT", self.folder / "runs")
        runs_root.start()
        self.addCleanup(runs_root.stop)

    def test_loads_requested_case_instead_of_first_dataset_entry(self):
        cases = [
            {
                "instance_id": f"example__project-{number}",
                "repo": "example/project",
                "base_commit": f"commit-{number}",
                "problem_statement": f"Bug {number}",
            }
            for number in (1, 2)
        ]
        snapshot = self.folder / "project-commit-2"
        with (
            patch("src.cases.load_case.load_dataset", return_value=cases) as dataset,
            patch("src.cases.load_case.get_snapshot", return_value=snapshot) as get_snapshot,
        ):
            self.assertEqual(load_case("example__project-2"), ("Bug 2", snapshot))
        dataset.assert_called_once_with(
            "SWE-bench/SWE-bench_Verified", revision=DATASET_REVISION, split="test",
        )
        get_snapshot.assert_called_once_with("example/project", "commit-2")

    def test_unknown_case_does_not_download_another_snapshot(self):
        with (
            patch("src.cases.load_case.load_dataset", return_value=[]),
            patch("src.cases.load_case.get_snapshot") as get_snapshot,
        ):
            with self.assertRaisesRegex(ValueError, "Case not found"):
                load_case("example__missing-1")
        get_snapshot.assert_not_called()

    def test_new_case_records_its_condition_and_repetition(self):
        case_id = "example__project-2"
        snapshot = self.folder / "project-commit-2"
        with (
            patch("src.baseline.DockerEnvironment"),
            patch("src.baseline.BaselineModel"),
            patch("src.baseline.DefaultAgent") as agent_class,
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            agent = agent_class.return_value
            agent.cost = 0
            agent.n_calls = 1
            agent.run.return_value = {"exit_status": "Submitted", "submission": "Diagnosis"}
            result = run_diagnosis(
                "Bug 2", snapshot, "with-tree", case_id=case_id, repetition=2,
            )
        output = self.folder / "runs/example__project-2/diagnoses/with-tree/run-2.json"
        self.assertEqual(agent_class.call_args.kwargs["output_path"], output)
        self.assertTrue(output.parent.is_dir())
        self.assertEqual(result["submission"], "Diagnosis")
        saved_path, metadata = agent.save.call_args.args
        self.assertEqual(saved_path, output)
        self.assertEqual(metadata["info"]["case_id"], case_id)
        self.assertEqual(metadata["info"]["condition"], "with-tree")
        self.assertEqual(metadata["info"]["repetition"], 2)
        self.assertEqual(metadata["info"]["source_snapshot"], snapshot.name)
        self.assertFalse((self.folder / "runs/example__project-1").exists())

    def test_existing_diagnosis_stops_before_docker_or_model_creation(self):
        case_id = "example__project-1"
        output = get_diagnosis_path(case_id, "baseline", 1)
        output.parent.mkdir(parents=True)
        output.write_text("Original diagnosis")
        with (
            patch("src.baseline.DockerEnvironment") as environment,
            patch("src.baseline.BaselineModel") as model,
        ):
            with self.assertRaises(FileExistsError):
                run_diagnosis("Bug 1", self.folder, "baseline", case_id=case_id, repetition=1)
        environment.assert_not_called()
        model.assert_not_called()
        self.assertEqual(output.read_text(), "Original diagnosis")


if __name__ == "__main__":
    unittest.main()
