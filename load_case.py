from datasets import load_dataset
from repo_snapshot import get_snapshot


def load_case():
    cases = load_dataset("SWE-bench/SWE-bench_Verified", split="test")
    case = cases[0]

    repo = case["repo"]
    commitToLoad = case["base_commit"]
    issue = case["problem_statement"]

    sourceFolder = get_snapshot(repo, commitToLoad)

    return issue, sourceFolder


if __name__ == "__main__":
    load_case()
