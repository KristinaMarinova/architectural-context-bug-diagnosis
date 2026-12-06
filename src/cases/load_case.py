import argparse

from datasets import load_dataset
from src.cases.repo_snapshot import get_snapshot


DATASET_REVISION = "78f471bf655a3137b2e8a75af1501690ec009ec3"
DEFAULT_CASE_ID = "astropy__astropy-12907"


def load_case(case_id=DEFAULT_CASE_ID):
    """Load the requested benchmark case and obtain its pre-fix source snapshot.

    Use the pinned SWE-bench Verified revision and reuse the local snapshot
    when it is already available.

    Returns:
        tuple[str, Path]: Issue description and local source directory for the
        case's base commit.
    """
    cases = load_dataset("SWE-bench/SWE-bench_Verified", revision=DATASET_REVISION, split="test")
    case = next((case for case in cases if case["instance_id"] == case_id), None)
    if case is None:
        raise ValueError(f"Case not found in the pinned SWE-bench Verified dataset: {case_id}")
    source_folder = get_snapshot(case["repo"], case["base_commit"])
    return case["problem_statement"], source_folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download a benchmark case's pre-fix source.")
    parser.add_argument("--case", default=DEFAULT_CASE_ID)
    arguments = parser.parse_args()
    _, source_folder = load_case(arguments.case)
    print(source_folder)
