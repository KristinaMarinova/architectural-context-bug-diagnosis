import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNS_ROOT = PROJECT_ROOT / "runs"
CONDITIONS = ("baseline", "with-tree")
REPETITIONS = (1, 2, 3)


def get_case_directory(case_id):
    """Locate a case's artifacts without allowing paths outside the runs directory."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", case_id):
        raise ValueError("The case ID must be a single directory name.")

    return RUNS_ROOT / case_id


def get_diagnosis_path(case_id, condition, repetition):
    """Keep each condition and repetition separate within its benchmark case."""
    if condition not in CONDITIONS:
        raise ValueError(f"Condition must be one of {CONDITIONS}.")

    if repetition not in REPETITIONS:
        raise ValueError("Repetition must be 1, 2, or 3.")

    return get_case_directory(case_id) / "diagnoses" / condition / f"run-{repetition}.json"
