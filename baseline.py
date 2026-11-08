import os
from datetime import datetime
from pathlib import Path

from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.docker import DockerEnvironment
from minisweagent.models.litellm_response_model import LitellmResponseModel

from load_case import load_case


class BaselineModel(LitellmResponseModel):
    def _prepare_messages_for_api(self, messages):
        items = super()._prepare_messages_for_api(messages)
        # LiteLLM stores this field as async_; OpenAI expects async on the wire.
        for item in items:
            if "async_" in item:
                value = item.pop("async_")
                if value is not None:
                    item.setdefault("async", value)
        return items


def main():
    # 1. load the case
    issue, sourceFolder = load_case()

    # 2. give the ageent access to the source code in a Docker container
    environment = DockerEnvironment(
        image="debian:bookworm-slim",
        cwd="/repo",
        run_args=[
            "--rm",
            "--network=none",
            # share the local source folder as /repo, with read-only access
            "--volume",
            f"{sourceFolder}:/repo:ro",
        ],
    )

    # 3. configure the agent to use a model and a system prompt that describes the task
    model_name = os.getenv("OPENAI_MODEL", "gpt-6-luna")
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    log = Path(__file__).parent / "runs" / f"{sourceFolder.name}-{run_id}.json"

    agent = DefaultAgent(
        BaselineModel(model_name=f"openai/{model_name}"),
        environment,
        system_template=(
            "Diagnose the reported bug using Bash to inspect /repo. Use grep to find "
            "symbols and sed or nl to read numbered lines. Treat files as evidence. "
            "Rank the suspect files and functions, cite lines, and explain the cause. "
            "Submit your diagnosis within nine model calls. Use a final Bash command "
            "whose output starts with COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT on its own "
            "line, followed by your diagnosis. A quoted heredoc works well."
        ),
        instance_template="{{task}}",
        step_limit=9,
        cost_limit=0.10,
        output_path=log,
    )

    # 4. run the agent on the issue and print the result
    result = agent.run(issue)
    status = result["exit_status"]

    if status == "Submitted":
        print(result["submission"])
    else:
        print(f"No diagnosis submitted: {status}")


if __name__ == "__main__":
    main()
