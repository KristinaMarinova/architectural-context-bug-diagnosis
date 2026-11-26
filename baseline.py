import argparse
import os
from datetime import datetime
from pathlib import Path
from time import perf_counter

from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.docker import DockerEnvironment
from minisweagent.models.litellm_response_model import LitellmResponseModel

from load_case import load_case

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


def run_log_path(source_folder, condition):
    """Create the runs directory and construct a timestamped log path.

    Args:
        source_folder (Path): Repository snapshot whose name identifies the run.
        condition (str): Experiment condition included in the log filename.

    Returns:
        Path: JSON log path containing the snapshot name, condition, and timestamp.
    """
    runs_folder = Path(__file__).parent / "runs"
    runs_folder.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    return runs_folder / f"{source_folder.name}-{condition}-{timestamp}.json"


def run_diagnosis(prompt, source_folder, condition):
    """Run a fresh debugging agent and save its diagnosis trajectory.

    Mount the snapshot read-only in Docker and use the configured model and
    agent limits. Save elapsed time and print estimated cost after agent.run,
    including when that call raises an exception.

    Args:
        prompt (str): Bug report and any additional repository overview.
        source_folder (Path): Local repository snapshot mounted inside Docker.
        condition (str): Experiment condition used to identify the run log.

    Returns:
        dict: Agent result containing the exit status and any submitted diagnosis.
    """

    log = run_log_path(source_folder, condition)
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
        agent.save(log, {"info": {"elapsed_seconds": perf_counter() - start}})
        print(f"{condition}: estimated API cost ${agent.cost:.6f} ({agent.n_calls} calls)")


def main():
    """Run the pilot diagnosis with an optional dependency tree.

    Read the optional --tree text file and append it to the loaded bug report.
    Run the selected condition and print its diagnosis or termination status.

    Returns:
        None: Results are logged and the outcome is printed.

    Raises:
        SystemExit: If command-line arguments are invalid.
        OSError: If the supplied tree file cannot be read.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", type=Path)
    tree_path = parser.parse_args().tree

    # 1. Load the bug report and choose the prompt for this run.
    bug_report, source_folder = load_case()

    if tree_path is None:
        prompt = bug_report
        condition = "baseline"
    else:
        tree = tree_path.read_text(encoding="utf-8")
        prompt = f"{bug_report}\n\nRepository overview:\n{tree}"
        condition = "with-tree"

    result = run_diagnosis(prompt, source_folder, condition)

    if result["exit_status"] == "Submitted":
        print(result["submission"])
    else:
        print(f"No diagnosis submitted: {result['exit_status']}")


if __name__ == "__main__":
    main()


# python baseline.py                             # Bug report only
# python baseline.py --tree runs/astropy-tree.txt # Same report plus the tree
