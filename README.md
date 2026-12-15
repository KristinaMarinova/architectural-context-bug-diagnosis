# Architectural Context for Bug Diagnosis with LLMs

Neural Code Analysis · Kristina Marinova and Stipe Peran · [Project proposal](docs/reports%20and%20templates/NCA_Proposal_Marinova_Peran.pdf)

Does a map of a project's modules and dependencies help a language model find and explain a reported bug?

## Experiment

We compare two conditions on **50 bugs from SWE-bench Verified**:

- **Baseline:** the model receives the bug report and can explore the code before the fix.
- **With a map:** the model receives the same report and tools, plus a dependency map built from the code.

Each condition is run three times in fresh sessions (**300 runs in total**). The fix is hidden until evaluation. We assess bug localization, explanation quality, time, and cost.

The [case list](docs/evaluation/cases.json) contains the pilot `astropy__astropy-12907` and 49 randomly selected cases. Kristina runs cases 1–25 and Stipe runs cases 26–50.

To reproduce the selection, use the [pinned dataset revision](src/cases/load_case.py), sort the remaining 499 IDs, and apply `random.Random(42).sample(ids, 49)` in Python 3.12.16.

## Reproduce the report offline

Run these commands from the repository root in a separate Python environment. They use the saved diagnoses, localization results and judge ratings. No API key, Docker container or model calls are needed.

```bash
python3 -m pip install -r docs/evaluation/analysis/requirements.txt
python3 docs/evaluation/analysis/analysis.py . > docs/evaluation/analysis/checks.txt
python3 docs/evaluation/analysis/token_analysis.py . > docs/evaluation/analysis/tokens-checks.txt
```

The scripts regenerate CSV files and figures in [docs/evaluation/analysis](docs/evaluation/analysis/README.md). For Table 2, use [repetitions.csv](docs/evaluation/analysis/repetitions.csv) for the rates and sample standard deviations and [statistics.csv](docs/evaluation/analysis/statistics.csv) for paired differences and intervals. See the [localization guide](docs/evaluation/localization.md) to rebuild the patch matches separately.

## Deadlines (2026)

- **19 Nov:** midway report (midnight).
- **16 Dec:** final report and reproduction materials.
- **17 Dec:** five-minute group presentation.

## Local setup

Install Python 3.12.16 and create a virtual environment using uv:

```bash
uv python install 3.12.16
uv venv --python 3.12.16 --seed .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Required packages and their versions are listed in requirements.txt.

Start Docker and configure the diagnosis model:

```bash
docker pull debian:bookworm-slim
export OPENAI_MODEL="gpt-6-luna"
```

Set `OPENAI_API_KEY` in your local `.env` file for diagnoses and judging.
Never commit the key. Load the file with:

```bash
set -a; source .env; set +a
```

In your IDE, select `.venv/bin/python` as the interpreter.

## Running the experiment

Run the following commands from the project root with `.venv` active. The example uses the Astropy pilot, but you can replace `case_id` with any assigned case.

### Prepare the code and dependency map

```bash
case_id="astropy__astropy-12907"
case_runs="runs/$case_id"

# Download or reuse the code before the fix.
source_folder="$(python -m src.cases.load_case --case "$case_id")"

# Extract the code structure using Tree-sitter.
python -m src.maps.extract_structure "$source_folder" "$case_runs/maps/structure.json"

# Build file-to-file dependencies.
python -m src.maps.build_dependencies "$case_runs/maps/structure.json" "$case_runs/maps/dependencies.json"

# Generate the dependency tree.
python -m src.maps.render_dependency_tree "$case_runs/maps/dependencies.json" "$case_runs/maps/tree.txt"
```

The scripts create the required `runs/` directories automatically.

To measure an existing map again from its local source snapshot:

```bash
python -m src.maps.measure_timings "$case_id" "$source_folder"
```

This records parsing, import resolution, and rendering time in `maps/timing.json`.
It checks that the rebuilt map matches `tree.txt` and refuses to overwrite a timing.
Downloads and file saving are excluded from the measured time.
It does not run diagnoses or judging.

### Run the diagnoses

Use the same model and settings for both conditions:

```bash
# Baseline
python -m src.baseline --case "$case_id" --repetition 1

# With a dependency map
python -m src.baseline --case "$case_id" --repetition 1 --tree "$case_runs/maps/tree.txt"
```

Repeat both commands with `--repetition 2` and `--repetition 3`.

Each command starts a fresh agent. Results are saved in `runs/<case-id>/diagnoses/<baseline|with-tree>/run-N.json` without overwriting existing runs.

Each run allows up to 9 calls and stops after a call if the estimated cost reaches $0.01. Keep incomplete runs without increasing the call limit.

The diagnosis is stored in `info.submission` and the estimated cost in USD in `info.model_stats.instance_cost`. Add the six run costs to calculate the total cost per case.

## Evaluation

### Human evaluation

Both students independently review the same 60 planned runs (10 non-pilot cases × 2 conditions × 3 repetitions).

Record correctness, clarity, and short justifications in your assessment file under [docs/evaluation](docs/evaluation), using the [rubric](docs/evaluation/rubric.md).

Complete your assessment before reading the judge's or the other researcher's scores.

### Automated evaluation

We use GPT-6.2 Astra with medium reasoning and the same rubric. The judge receives the issue, developer diff, diagnosis, and rubric. The issue and diff come from the pinned SWE-bench Verified dataset. No additional source code is provided.

Use the Batch API:

```bash
python -m src.judge_batch prepare all --label official
python -m src.judge_batch submit all --label official
python -m src.judge_batch status all --label official
```

The runner automatically reads `OPENAI_API_KEY` from the project's `.env` file.
If the key is missing or empty, the runner stops.

- `prepare`: creates the batch without API calls.
- `submit`: starts paid processing.
- `status`: checks progress and saves completed results and costs.

Use a case ID instead of `all` to evaluate a single case. Both conditions and all repetitions are included, skipping missing diagnoses.

Official results are saved directly in `judgeResults/`, which is not ignored by Git:

- `<case-id>/<condition>/run-N.json`: evaluation results.
- `costs.json`: token usage and estimated cost.
- `state.json`, `batch.json` and JSONL files: batch progress, requests and responses.

The label names the batch; it does not add a folder inside `judgeResults/`.

Compare the judge's scores with the independent human assessments.
