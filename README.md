# Architectural Context for Bug Diagnosis with LLMs

Neural Code Analysis · Kristina Marinova and Stipe Peran · [Project proposal](docs/reports%20and%20templates/NCA_Proposal_Marinova_Peran.pdf)

Does a map of a project's modules and dependencies help a language model find and explain a reported bug?

## Experiment

For each of **50 bugs from SWE-bench Verified**, we compare two setups:

- **Baseline:** the model reads the bug report and can search the code as it was before the fix.
- **With a map:** the model gets the same report and tools, plus a map built from the code alone.

We run each setup three times in fresh sessions (**300 runs**). We keep the fix hidden until scoring, then compare the locations the model identifies with the actual fix. We also review each explanation and record time and cost.

The fixed [case list](docs/evaluation/cases.json) contains pilot `astropy__astropy-12907` and 49 random cases.
Kristina runs cases 1–25; Stipe runs cases 26–50, with three repetitions per setup.
To reproduce the selection, use the [pinned dataset revision](src/cases/load_case.py), sort the other 499 IDs, and apply `random.Random(42).sample(ids, 49)` in Python 3.12.16.

## Deadlines (2026)

- **19 Nov, midnight:** midway report only.
- **16 Dec:** final report and materials to reproduce the study.
- **17 Dec:** five-minute group presentation.

## Local setup

Use Python 3.12.16 (recorded in `.python-version`) and one environment named `.venv`.
With uv installed:

```bash
uv python install 3.12.16
uv venv --python 3.12.16 --seed .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`requirements.txt` pins the direct baseline dependencies, including LiteLLM MCP
support. Transitive dependencies are not fully locked.

For the baseline, start Docker and download its image:

```bash
docker pull debian:bookworm-slim
export OPENAI_MODEL="gpt-6-luna"
```

Set `OPENAI_API_KEY` in your local shell without committing it. Each diagnosis
uses the API billing associated with your key. Judging uses a separate `OPENAI_JUDGE_API_KEY`.
If the keys are in your local `.env`, load them with `set -a; source .env; set +a`.
In an IDE, select `.venv/bin/python` as the interpreter.

## Diagnosing the first Astropy bug

Pilot pipeline for `astropy__astropy-12907` (change `case_id` below for another assigned case):

1. Get the SWE-bench issue and the Astropy code from before the fix.
2. Give the agent the issue and access to the code. Save its diagnosis.
3. Build a compact dependency tree from that same code.
4. Run a fresh agent with the same issue, code, and settings, adding the tree to the prompt. Save its diagnosis.
5. Manually compare both diagnoses with the reference fix. Record the time and cost of each run.

After installing the Python dependencies, run these commands from the project
root with `.venv` active. They work with an empty or missing `runs/` folder.

```bash
case_id="astropy__astropy-12907"
case_runs="runs/$case_id"

# Download the Astropy source as it was before the fix (or reuse the local copy).
source_folder="$(python -m src.cases.load_case --case "$case_id")"

# Parse the Python files with Tree-sitter. This also creates runs/.
python -m src.maps.extract_structure "$source_folder" "$case_runs/maps/structure.json"

# Read the structure and write the file-to-file imports.
python -m src.maps.build_dependencies "$case_runs/maps/structure.json" "$case_runs/maps/dependencies.json"

# Turn those imports into the text tree the model will receive.
python -m src.maps.render_dependency_tree "$case_runs/maps/dependencies.json" "$case_runs/maps/tree.txt"
```

For the two paid diagnoses, use the same terminal and model settings. Each command starts a fresh agent
and saves its own result.

```bash
python -m src.baseline --case "$case_id" --repetition 1  # Original issue
python -m src.baseline --case "$case_id" --repetition 1 --tree "$case_runs/maps/tree.txt"  # Issue plus tree
```

Repeat with `--repetition 2` and `--repetition 3`. Results are saved under
`runs/<case-id>/diagnoses/<baseline|with-tree>/run-N.json`; existing runs are not overwritten.
Keep incomplete attempts without increasing their call limit.

LiteLLM estimates the cost from OpenAI’s token counts and the model’s prices.
mini-SWE-agent saves each run’s estimate in USD under `info.model_stats.instance_cost`. The script also prints it.
Add all six estimates for the case total. Each run allows up to 9 calls.
After each call, the agent stops if the estimated total is $0.01 or more.

Open the two JSON files printed by the commands. Compare their `info.submission`
texts side by side.

## Evaluation

Both researchers independently review the same 60 planned runs (10 non-pilot cases × 2 setups × 3 repetitions).
Record correctness, clarity, and short reasons in your assessment file under [docs/evaluation](docs/evaluation),
following the [rubric](docs/evaluation/rubric.md), before reading the judge's or the other reviewer's scores.
Leave ratings blank for missing diagnoses and explain why.

The judge uses GPT-6.2 Astra with medium reasoning and the same rubric. Prepare
`runs/<case-id>/evaluation/reference.json` with `instance_id`, `problem_statement`, `patch`,
and `source_context` (relevant pre-fix code with filenames and line numbers).
Then score the submitted diagnoses:

```bash
python -m src.judge "$case_id" baseline --repetition 1
python -m src.judge "$case_id" with-tree --repetition 1
```

Repeat for repetitions 2 and 3; use `--dry-run` to inspect a prompt without an API call.
Compare the judge's ratings with the independent human ratings.
See [runs](runs/README.md) for saved files and cleaning before commit, and [observations](docs/evaluation/observations.md) for progress.
