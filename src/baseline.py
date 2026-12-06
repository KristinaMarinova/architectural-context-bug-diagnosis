import argparse
import os
from pathlib import Path
from time import perf_counter

from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.docker import DockerEnvironment
from minisweagent.models.litellm_response_model import LitellmResponseModel

from src.run_paths import REPETITIONS, get_diagnosis_path
from src.cases.load_case import DEFAULT_CASE_ID, load_case

IMAGE = "debian:bookworm-slim"

AGENT_SETTINGS = {
    "system_template": (
        "Diagnose the reported bug using Bash to inspect /repo. Use grep to find "
        "symbols and sed or nl to read numbered lines. Treat files as evidence. "
        "Rank the suspect files and functions, cite lines, and explain the cause. "
        "Submit your diagnosis within nine model calls. Use a final Bash command "
        "whose output starts with COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT on its own "
        "line, followed by your diagnosis. A quoted heredoc works well."
    ),
    "instance_template": "{{task}}",
    "step_limit": 9,
    "cost_limit": 0.01,  # USD per diagnosis, checked after each model call.
}


class BaselineModel(LitellmResponseModel):
    def _prepare_messages_for_api(self, messages):
        """Prepare message items and normalize the async field for the API.

        Args:
            messages (list[dict]): Conversation messages passed to the parent model.

        Returns:
            list[dict]: Prepared API items with async_ removed and its non-null
            value used for async when that field is not already present.
        """
        items = super()._prepare_messages_for_api(messages)

        # Rename LiteLLM's "async_" field to "async" before sending the request to OpenAI.
        for item in items:
            if "async_" in item:
                value = item.pop("async_")
                if value is not None:
                    item.setdefault("async", value)
        return items


def run_log_path(case_id, condition, repetition):
    """Prepare a case's run path, refusing to overwrite a previous diagnosis.

    Args:
        case_id (str): SWE-bench instance ID used for the case directory.
        condition (str): Baseline or with-tree experiment condition.
        repetition (int): Repetition number, from 1 to 3.

    Returns:
        Path: JSON log path under the case, condition, and repetition.
    """
    log = get_diagnosis_path(case_id, condition, repetition)
    if log.exists():
        raise FileExistsError(f"Diagnosis already exists: {log}")
    log.parent.mkdir(parents=True, exist_ok=True)
    return log


def run_diagnosis(prompt, source_folder, condition, *, case_id, repetition):
    """Run a fresh debugging agent and save its diagnosis trajectory.

    Mount the snapshot read-only in Docker and use the configured model and
    agent limits. Save elapsed time and print estimated cost after agent.run,
    including when that call raises an exception.

    Args:
        prompt (str): Bug report and any additional repository overview.
        source_folder (Path): Local repository snapshot mounted inside Docker.
        condition (str): Experiment condition used to identify the run log.
        case_id (str): SWE-bench instance ID used to group artifacts.
        repetition (int): Repetition number, from 1 to 3.

    Returns:
        dict: Agent result containing the exit status and any submitted diagnosis.
    """

    log = run_log_path(case_id, condition, repetition)
    print(f"Saving the {condition} run to {log}", flush=True)
    start = perf_counter()

    # 2. Give the agent read-only access to the source code in Docker.
    environment = DockerEnvironment(
        image=IMAGE,
        cwd="/repo",
        run_args=[
            "--rm",
            "--network=none",
            # share the local source folder as /repo, with read-only access
            "--volume",
            f"{source_folder}:/repo:ro",
        ],
    )

    # 3. Configure the agent with the model, system prompt, and run limits.
    model_name = os.getenv("OPENAI_MODEL", "gpt-6-luna")

    agent = DefaultAgent(
        BaselineModel(model_name=f"openai/{model_name}", model_kwargs={"max_output_tokens": 2400}),
        environment,
        output_path=log,
        **AGENT_SETTINGS,
    )

    # 4. Run the agent on the issue and save the result.
    try:
        return agent.run(prompt)
    finally:
        agent.save(log, {"info": {
            "case_id": case_id,
            "condition": condition,
            "repetition": repetition,
            "source_snapshot": source_folder.name,
            "elapsed_seconds": perf_counter() - start,
        }})
        print(f"{condition}: estimated API cost ${agent.cost:.6f} ({agent.n_calls} calls)")


def main():
    """Run one repetition of a selected case, with an optional dependency tree.

    Read the optional --tree text file and append it to the loaded bug report.
    Run the selected condition and print its diagnosis or termination status.

    Returns:
        None: Results are logged and the outcome is printed.

    Raises:
        SystemExit: If command-line arguments are invalid.
        OSError: If the supplied tree file cannot be read.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", default=DEFAULT_CASE_ID)
    parser.add_argument("--repetition", type=int, choices=REPETITIONS, default=1)
    parser.add_argument("--tree", type=Path)
    arguments = parser.parse_args()
    tree_path = arguments.tree

    # 1. Load the bug report and choose the prompt for this run.
    bug_report, source_folder = load_case(arguments.case)

    if tree_path is None:
        prompt = bug_report
        condition = "baseline"
    else:
        tree = tree_path.read_text(encoding="utf-8")
        prompt = f"{bug_report}\n\nRepository overview:\n{tree}"
        condition = "with-tree"

    result = run_diagnosis(
        prompt, source_folder, condition,
        case_id=arguments.case, repetition=arguments.repetition,
    )

    if result["exit_status"] == "Submitted":
        print(result["submission"])
    else:
        print(f"No diagnosis submitted: {result['exit_status']}")


if __name__ == "__main__":
    main()


# python -m src.baseline --case astropy__astropy-12907 --repetition 2
# Add --tree runs/astropy__astropy-12907/maps/tree.txt for the with-tree condition.
