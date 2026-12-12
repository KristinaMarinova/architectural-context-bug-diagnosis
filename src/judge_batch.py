"""Judge one case or all selected cases with Astra Batch and shared-evidence caching."""

import argparse
import json
import os
import re

from datetime import datetime, timezone
from hashlib import sha256

from dotenv import dotenv_values
from openai import OpenAI
from openai.types.responses import Response

from src.judge import (
    DEFAULT_MODEL,
    Judgment,
    TOKEN_PRICES,
    build_judge_prompt,
    build_judge_request,
    calculate_cost,
    load_judge_cases,
)

from src.run_paths import (
    PROJECT_ROOT,
    CONDITIONS,
    REPETITIONS,
    get_diagnosis_path,
)


def prepare_requests(case_id, label):
    if case_id == "all":
        cases = json.loads((PROJECT_ROOT / "docs/evaluation/cases.json").read_text())

        return [
            request
            for case in cases
            for request in prepare_requests(case["instance_id"], label)
        ]

    reference = load_judge_cases()[case_id]

    if reference["instance_id"] != case_id:
        raise ValueError("Reference case ID does not match the requested case.")

    requests = []

    for condition in CONDITIONS:
        for repetition in REPETITIONS:
            diagnosis_path = get_diagnosis_path(case_id, condition, repetition)
            run = json.loads(diagnosis_path.read_text())

            if (
                run["info"].get("exit_status") != "Submitted"
                or not run["info"].get("submission", "").strip()
            ):
                continue

            body = build_judge_request(build_judge_prompt(run, reference))

            # Keep experiment-specific cache keys within the API's 64-character limit.
            body["prompt_cache_key"] = sha256(f"{label}:{case_id}".encode()).hexdigest()

            requests.append(
                {
                    "custom_id": f"{case_id}/{condition}/run-{repetition}",
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": body,
                }
            )

    return requests


def save_json(path, value):
    temporary = path.with_suffix(".tmp")

    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

    temporary.replace(path)


def create_judge_client():
    key = (dotenv_values(PROJECT_ROOT / ".env").get("OPENAI_API_KEY") or "").strip()

    if not key:
        raise ValueError("Set OPENAI_API_KEY in the project .env file.")

    for variable in ("OPENAI_ORG_ID", "OPENAI_PROJECT_ID"):
        os.environ.pop(variable, None)

    return OpenAI(
        api_key=key,
        base_url="https://api.openai.com/v1",
        max_retries=0,
        timeout=90,
    )


def submit(client, directory, requests, case_id, label):
    """Persist submission state and never automatically create a second batch."""

    state_path = directory / "state.json"

    if state_path.exists():
        raise FileExistsError(
            "Submission state already exists; "
            "use status instead of submitting again."
        )

    state = {
        "label": label,
        "case_id": case_id,
        "model": DEFAULT_MODEL,
        "planned_requests": len(requests),
        "case_ids": sorted({item["custom_id"].split("/")[0] for item in requests}),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "status": "uploading",
    }

    save_json(state_path, state)

    input_path = directory / "requests.jsonl"

    input_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in requests)
    )

    with input_path.open("rb") as source:
        uploaded = client.files.create(
            file=source,
            purpose="batch",
        )

    state.update(
        {
            "input_file_id": uploaded.id,
            "status": "creating_batch",
        }
    )

    save_json(state_path, state)

    batch = client.batches.create(
        input_file_id=uploaded.id,
        endpoint="/v1/responses",
        completion_window="24h",
        metadata={"experiment": label},
    )

    state.update(
        {
            "batch_id": batch.id,
            "status": batch.status,
        }
    )

    save_json(state_path, state)

    save_json(
        directory / "batch.json",
        batch.model_dump(exclude_none=True),
    )

    print(f"Submitted {len(requests)} requests; status: {batch.status}.")


def collect(client, directory):
    """Record actual usage and Batch costs without printing any judge ratings."""

    state = json.loads((directory / "state.json").read_text())

    batch = client.batches.retrieve(state["batch_id"])

    save_json(
        directory / "batch.json",
        batch.model_dump(exclude_none=True),
    )

    state["status"] = batch.status

    save_json(directory / "state.json", state)

    print(
        f"Batch status: {batch.status}; "
        f"requests: {batch.request_counts.model_dump() if batch.request_counts else {}}"
    )

    if batch.status not in {
        "completed",
        "failed",
        "expired",
        "cancelled",
    }:
        return

    requests = {
        item["custom_id"]: item
        for item in map(
            json.loads,
            (directory / "requests.jsonl").read_text().splitlines(),
        )
    }

    records = []

    for name, file_id in (
        ("output.jsonl", batch.output_file_id),
        ("errors.jsonl", batch.error_file_id),
    ):
        if file_id:
            content = client.files.content(file_id).text

            (directory / name).write_text(content)

            records.extend(
                json.loads(line) for line in content.splitlines() if line.strip()
            )

    results = []
    seen = set()

    for record in records:
        output_id = record["custom_id"]

        if output_id not in requests or output_id in seen:
            raise ValueError("Unexpected or duplicate batch result ID.")

        seen.add(output_id)

        response_record = record.get("response") or {}
        body = response_record.get("body") or {}

        summary = {
            "output_id": output_id,
            "status": "failed",
            "cost_usd": None,
            "usage": body.get("usage"),
        }

        response = None

        if response_record.get("status_code") == 200:
            response = Response.model_validate(body)

            if response.usage:
                summary["cost_usd"] = round(
                    calculate_cost(response.usage) / 2,
                    9,
                )

            if response.status == "completed" and response.model.startswith(
                DEFAULT_MODEL
            ):
                try:
                    judgment = Judgment.model_validate_json(
                        response.output_text
                    ).model_dump()

                    summary["status"] = "scored"

                except ValueError:
                    pass

        case_id, condition, run_name = output_id.split("/")

        path = directory / case_id / condition / f"{run_name}.json"

        path.parent.mkdir(parents=True, exist_ok=True)

        result = {
            "output_id": output_id,
            "metadata": {
                **summary,
                "model": response.model if response else None,
                "batch_id": batch.id,
                "response_id": response.id if response else None,
                "request_sha256": sha256(
                    json.dumps(
                        requests[output_id],
                        sort_keys=True,
                    ).encode()
                ).hexdigest(),
                "pricing_basis": (
                    "Batch rates: 50% of Standard, " "including cache writes and reads"
                ),
            },
        }

        if summary["status"] == "scored":
            result["judgment"] = judgment

        save_json(path, result)

        results.append(summary)

    for output_id in requests.keys() - seen:
        results.append(
            {
                "output_id": output_id,
                "status": "missing",
                "cost_usd": None,
                "usage": None,
            }
        )

    summary = {
        "case_id": state["case_id"],
        "model": DEFAULT_MODEL,
        "batch_status": batch.status,
        "scored": sum(item["status"] == "scored" for item in results),
        "estimated_cost_usd": round(
            sum(item["cost_usd"] or 0 for item in results),
            9,
        ),
        "unknown_cost_attempts": sum(item["cost_usd"] is None for item in results),
        "pricing_usd_per_million": {
            key: value / 2 for key, value in TOKEN_PRICES.items()
        },
        "pricing_source": ("https://developers.openai.com/api/docs/pricing"),
        "cost_note": (
            "Estimate from actual token usage at Batch list prices; " "not an invoice."
        ),
        "results": results,
    }

    save_json(directory / "costs.json", summary)

    print(
        f"Saved {summary['scored']}/{len(requests)} assessments; "
        f"estimated Batch cost ${summary['estimated_cost_usd']:.6f}."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "action",
        choices=["prepare", "submit", "status"],
    )

    parser.add_argument(
        "case_id",
        help="A case ID, or 'all' for the fixed case list.",
    )

    parser.add_argument(
        "--label",
        required=True,
    )

    arguments = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", arguments.label):
        raise ValueError("Invalid experiment label.")

    directory = PROJECT_ROOT / "judgeResults"

    directory.mkdir(parents=True, exist_ok=True)

    if arguments.action == "prepare":
        if (directory / "state.json").exists():
            raise FileExistsError("This experiment has already been submitted.")

        requests = prepare_requests(
            arguments.case_id,
            arguments.label,
        )

        (directory / "requests.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in requests)
        )

        print(f"Prepared {len(requests)} independent requests; " "no API calls made.")

        return

    if arguments.action == "status":
        state = json.loads((directory / "state.json").read_text())

        if (
            state["case_id"] != arguments.case_id
            or state["label"] != arguments.label
        ):
            raise ValueError("Case or label does not match the saved batch.")

    with create_judge_client() as client:
        if arguments.action == "submit":
            requests = prepare_requests(
                arguments.case_id,
                arguments.label,
            )

            submit(
                client,
                directory,
                requests,
                arguments.case_id,
                arguments.label,
            )

        else:
            collect(client, directory)


if __name__ == "__main__":
    main()
