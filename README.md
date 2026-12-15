# Architectural Context for Bug Diagnosis with LLMs

Neural Code Analysis · Kristina Marinova and Stipe Peran

[Final report](docs/reports%20and%20templates/final-report/report.pdf) · [Project proposal](docs/reports%20and%20templates/NCA_Proposal_Marinova_Peran.pdf) · [Midway report](docs/reports%20and%20templates/NCA_Midway_Report_Marinova_Peran.pdf)

Does a map of a project's modules and dependencies help a language model find and explain a reported bug?

This repository contains our implementation, saved experiment results, evaluation scripts, and report. To check the reported results, start with [Reproduce the saved results](#reproduce-the-saved-results). This does not require an API key or Docker.

## Contents

- [Experiment and main findings](#experiment-and-main-findings)
- [Reproduce the saved results](#reproduce-the-saved-results)
- [Run the tests](#run-the-tests)
- [Build the report PDF](#build-the-report-pdf)
- [Run new experiments](#run-new-experiments)
- [Evaluate diagnoses](#evaluate-diagnoses)
- [Where files are saved](#where-files-are-saved)

## Experiment and main findings

We compare two conditions on **50 bugs from SWE-bench Verified**:

- **Baseline:** the model receives the bug report and can explore the code before the fix.
- **With a map:** the model receives the same report and tools, plus a dependency map built from the code.

Each condition is run three times in fresh sessions, giving **300 attempts**. The developer's fix is hidden during diagnosis and used only for evaluation. We measure completion, file and function localization, explanation quality, calls, time, and estimated cost.

The agent produced 281 completed diagnoses. A separate model judged their explanations, and both students reviewed the same 58 available diagnoses from a planned sample of 60.

With a map, mean diagnosis time fell from 23.90 to 22.41 seconds, while total estimated diagnosis cost rose from $0.532 to $0.609 for 150 attempts per condition. Only time showed a statistically significant directional difference after the six comparisons were adjusted. There was no clear improvement in diagnosis quality. Diagnosis time includes container creation and excludes map preparation, so the overall time benefit depends on map reuse. The [report](docs/reports%20and%20templates/final-report/report.pdf) explains the results and limitations.

The [case list](docs/evaluation/cases.json) contains the pilot `astropy__astropy-12907` and 49 randomly selected cases. To reproduce the selection, use the [pinned dataset revision](src/cases/load_case.py), sort the remaining 499 IDs, and apply `random.Random(42).sample(ids, 49)` in Python 3.12.16.

## Reproduce the saved results

### Set up an analysis environment

Install [Git](https://git-scm.com/install/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). The commands below use Bash on macOS or Linux. Run each block in order and stop if a command fails. Unless a command explicitly changes directory, run it from the repository root.

```bash
git clone https://github.com/KristinaMarinova/architectural-context-bug-diagnosis.git
cd architectural-context-bug-diagnosis

uv python install 3.12.16
uv venv --python 3.12.16 --seed .venv
source .venv/bin/activate
python -m pip install -r docs/evaluation/analysis/requirements.txt
```

Cloning and installing packages need internet access. After setup, the saved-results analysis runs offline. In a new terminal, return to the repository and activate the environment again with `source .venv/bin/activate`.

### Rebuild the tables and figures

```bash
python docs/evaluation/analysis/analysis.py . > docs/evaluation/analysis/checks.txt
python docs/evaluation/analysis/token_analysis.py . > docs/evaluation/analysis/tokens-checks.txt
```

These scripts read the saved diagnoses, localization results, map timings, judge ratings, and human assessments. They update generated files in [docs/evaluation/analysis](docs/evaluation/analysis/README.md), without changing the saved runs or making model calls.

| Output | Purpose |
| --- | --- |
| `attempts.csv` | Measures for each diagnosis attempt |
| `repetitions.csv` | Rates for each repetition, used for the means and sample standard deviations in Table 2 |
| `statistics.csv` | Paired differences, confidence intervals, and statistical tests |
| `tokens-runs.csv`, `tokens-summary.csv` | Token usage and cost summaries for all 50 cases |
| `localization`, `efficiency`, and `tokens` figures (`.pdf` and `.png`) | Plots of the results |
| `checks.txt`, `tokens-checks.txt` | Counts and checks printed by the scripts |

The saved data should give **300 attempts**, **139 completed baseline diagnoses**, **142 completed map diagnoses**, **58 human-reviewed diagnoses**, and **1,970 diagnosis model calls**. See the [analysis guide](docs/evaluation/analysis/README.md) for the statistical methods and the [token notes](docs/evaluation/analysis/tokens-notes.md) for token accounting.

## Run the tests

With the environment active, install the project dependencies and run the unit tests:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The tests use temporary files and mocked services. They do not require an API key or a running Docker service and do not make paid model calls. A successful run ends with `OK`.

## Build the report PDF

Install [Tectonic](https://tectonic-typesetting.github.io/en-US/install.html). After regenerating the analysis figures, run:

```bash
(
    cd "docs/reports and templates/final-report" || exit 1
    tectonic report.tex
)
```

This rebuilds [report.pdf](docs/reports%20and%20templates/final-report/report.pdf) from the LaTeX source, bibliography, and efficiency figure. The parentheses keep your terminal in the repository root afterwards. The first build may download LaTeX resources. You can read the saved PDF without installing Tectonic.

## Run new experiments

This optional workflow creates new diagnoses and judge ratings. It requires Docker, internet access, and an OpenAI API key with paid access to the configured models. New model responses, timings, and costs may differ from the saved results.

### Prepare a separate experiment copy

The scripts use fixed `runs/` and `judgeResults/` folders. Use a separate clone so the original results remain available. Starting from the repository root with the environment above active:

```bash
deactivate
cd ..
git clone https://github.com/KristinaMarinova/architectural-context-bug-diagnosis.git architectural-context-bug-diagnosis-rerun
cd architectural-context-bug-diagnosis-rerun

mkdir -p data/reference-results
mv runs data/reference-results/runs
mv judgeResults data/reference-results/judgeResults

uv venv --python 3.12.16 --seed .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The bundled runs and judge ratings are now preserved under `data/reference-results/` in this experiment copy. Git will show their original paths as deleted here. Do not commit this preparation step.

Install and start [Docker](https://docs.docker.com/get-docker/), then download the container image:

```bash
docker pull debian:bookworm-slim
```

Create a local `.env` file in the experiment copy with your key:

```dotenv
OPENAI_API_KEY="your-api-key"
```

Load it and select the diagnosis model:

```bash
set -a
source .env
set +a
export OPENAI_MODEL="gpt-6-luna"
```

The `.env` file is ignored by Git. The judge runner reads this file directly, so setting the key only in the shell is not enough for judging. If using an IDE, select `.venv/bin/python` as the interpreter.

### Prepare maps and run diagnoses

Define these two helpers in the same Bash terminal. Each helper stops if one of its commands fails.

```bash
prepare_case() (
    case_id="$1"
    case_runs="runs/$case_id"
    source_folder="$(python -m src.cases.load_case --case "$case_id")" || exit 1

    python -m src.maps.extract_structure "$source_folder" "$case_runs/maps/structure.json" || exit 1
    python -m src.maps.build_dependencies "$case_runs/maps/structure.json" "$case_runs/maps/dependencies.json" || exit 1
    python -m src.maps.render_dependency_tree "$case_runs/maps/dependencies.json" "$case_runs/maps/tree.txt" || exit 1
    python -m src.maps.measure_timings "$case_id" "$source_folder" || exit 1
)

run_diagnoses() (
    case_id="$1"
    for repetition in 1 2 3; do
        python -m src.baseline --case "$case_id" --repetition "$repetition" || exit 1
        python -m src.baseline --case "$case_id" --repetition "$repetition" \
            --tree "runs/$case_id/maps/tree.txt" || exit 1
    done
)
```

Map preparation downloads or reuses the code before the fix, extracts its Python structure, resolves imports, and renders a dependency tree. The scripts create the output directories automatically. The timing script rebuilds the map, checks that it matches the saved tree, and measures parsing, dependency resolution, and rendering. Downloads and file saving are excluded. It refuses to overwrite an existing timing.

Choose **one** of the following options in a fresh experiment copy. The full case list includes the pilot, so do not run both options into the same output folders.

**One case, with three repetitions per condition:**

```bash
case_id="astropy__astropy-12907"
prepare_case "$case_id" && run_diagnoses "$case_id"
```

**All 50 cases, giving 300 attempts:**

```bash
python - <<'PY' > data/reproduction-cases.txt
import json
from pathlib import Path

cases = json.loads(Path("docs/evaluation/cases.json").read_text())
for case in cases:
    print(case["instance_id"])
PY

(
    while IFS= read -r case_id; do
        prepare_case "$case_id" || exit 1
        run_diagnoses "$case_id" || exit 1
    done < data/reproduction-cases.txt
)
```

Each diagnosis starts a fresh agent and saves `runs/<case-id>/diagnoses/<baseline|with-tree>/run-N.json`. Existing run files are not overwritten. Each map is reused across the three map-assisted repetitions.

Each run allows up to 9 calls and stops after a call if its estimated cost reaches $0.01. Keep unfinished attempts in the results without increasing their limits. The final diagnosis is stored in `info.submission`, and estimated cost in USD is stored in `info.model_stats.instance_cost`. Add the six run costs to calculate the total cost per case.

## Evaluate diagnoses

### File and function localization

The localization script compares the first predicted file and function with the locations changed by the developer's fix. To rebuild these matches for all 50 cases:

```bash
python -m src.localization --download --output docs/evaluation/localization-results.json
```

This requires all six run files for every case, either the bundled runs in the original clone or a completed full experiment in the separate copy. It does not call an LLM, but it may download the dataset and source snapshots. The [localization guide](docs/evaluation/localization.md) explains the matching rules and the `--arrow` option for a local dataset.

File localization covers all 50 cases. Function localization covers 46 because four cases have no suitable function target in the code before the fix. This is separate from token analysis, which includes all 50 cases.

### Human evaluation

The [manual sample](docs/evaluation/manual-sample.json) selects 10 non-pilot cases, with two conditions and three repetitions each. Of the 60 planned diagnoses, 58 were available in the saved experiment. Both students reviewed those same 58 diagnoses.

Use the [rubric](docs/evaluation/rubric.md) and [assessment template](docs/evaluation/assessment-blank-sample.md) to record correctness, clarity, and short reasons. Complete each review before reading the other reviewer's or judge's ratings. For new diagnoses, create new assessments rather than reusing scores for the original text. The analysis reads the two assessment files under `docs/evaluation/`.

### Model judging

GPT-6.2 Astra judges completed diagnoses once using medium reasoning and the same rubric. It receives the issue, developer patch, diagnosis, and rubric, without additional source files. The judge is not told whether the diagnosis came from a run with or without the dependency map.

In the fresh experiment copy, use the Batch API after the diagnosis runs are saved. For a one-case experiment, replace `all` below with that case ID. Use `all` only after running all 50 cases.

```bash
selection="all"
batch_label="reproduction"

python -m src.judge_batch prepare "$selection" --label "$batch_label"
python -m src.judge_batch submit "$selection" --label "$batch_label"
python -m src.judge_batch status "$selection" --label "$batch_label"
```

- `prepare` creates the request file without model calls. It may download the benchmark data.
- `submit` starts paid processing.
- `status` checks progress and saves available results and costs. Run it again later until the batch finishes, then check for failed requests.

Both conditions and all repetitions are included. Attempts without a final diagnosis are skipped, so a new experiment may have a different number of judged explanations. Missing run files must be resolved before preparing the batch.

The label identifies the batch and does not create a separate output folder. Existing batch state is protected from replacement. Results go directly into `judgeResults/`. Costs are estimates from token usage, not an API billing statement.

To analyse a new full experiment, first rebuild its localization results, collect its judge results, and complete its human assessments. Install the analysis requirements and run the commands in [Rebuild the tables and figures](#rebuild-the-tables-and-figures). This avoids combining new diagnoses with the original evaluation scores.

## Where files are saved

| Location | Contents |
| --- | --- |
| `src/`, `tests/` | Implementation and unit tests |
| `runs/<case-id>/maps/` | Saved dependency tree and map timing. New map generation also creates local structure and dependency JSON files |
| `runs/<case-id>/diagnoses/<condition>/run-N.json` | Agent messages, final diagnosis, calls, time, and estimated cost |
| `docs/evaluation/` | Case selection, rubric, human assessments, and localization results |
| `judgeResults/<case-id>/<condition>/run-N.json` | Judge ratings and reasons |
| `judgeResults/costs.json` | Judge token usage and estimated cost |
| `judgeResults/state.json`, `batch.json`, and JSONL files | Batch state, requests, and responses |
| `docs/evaluation/analysis/` | Analysis scripts, generated CSV files, checks, and figures |
| `docs/reports and templates/final-report/` | Report source, bibliography, and PDF |
| `data/`, `repos/` | Local datasets and source snapshots, excluded from Git |

The saved diagnoses, maps, timings, and judge results needed to reproduce the reported analysis are included in the repository.
