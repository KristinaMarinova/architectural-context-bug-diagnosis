from datasets import load_dataset
from repo_snapshot import get_snapshot


DATASET_REVISION = "78f471bf655a3137b2e8a75af1501690ec009ec3"


def load_case():
    """Load the first benchmark case and obtain its pre-fix source snapshot.

    Use the pinned SWE-bench Verified revision and reuse the local snapshot
    when it is already available.

    Returns:
        tuple[str, Path]: Issue description and local source directory for the
        case's base commit.
    """
    cases = load_dataset("SWE-bench/SWE-bench_Verified", revision=DATASET_REVISION, split="test")
    case = cases[0]
    source_folder = get_snapshot(case["repo"], case["base_commit"])
    return case["problem_statement"], source_folder


if __name__ == "__main__":
    load_case()
