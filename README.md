# Architectural Context for Bug Diagnosis with LLMs

Neural Code Analysis · Kristina Marinova and Stipe Peran · [Project proposal](docs/NCA_Proposal_Marinova_Peran.pdf)

Does a map of a project's modules and dependencies help a language model find and explain a reported bug?

## Experiment

For each of **50 bugs from SWE-bench Verified**, we compare two setups:

- **Baseline:** the model reads the bug report and can search the code as it was before the fix.
- **With a map:** the model gets the same report and tools, plus a map built from the code alone.

We run each setup three times in fresh sessions (**300 runs**). We keep the fix hidden until scoring, then compare the locations the model identifies with the actual fix. We also review each explanation and record time and cost.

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
uses the API billing associated with your key.
In an IDE, select `.venv/bin/python` as the interpreter.

## Diagnosing the first Astropy bug

Pilot pipeline for `astropy__astropy-12907`:

1. Get the SWE-bench issue and the Astropy code from before the fix.
2. Give the agent the issue and access to the code. Save its diagnosis.
3. Build a compact dependency tree from that same code.
4. Run a fresh agent with the same issue, code, and settings, adding the tree to the prompt. Save its diagnosis.
5. Manually compare both diagnoses with the reference fix. Record the time and cost of each run.

After installing the Python dependencies, run these four commands from the project
root with `.venv` active. They work with an empty or missing `runs/` folder.

```bash
# Download the Astropy source as it was before the fix (or reuse the local copy).
python load_case.py

# Parse the Python files with Tree-sitter. This also creates runs/.
python extract_structure.py repos/astropy-d16bfe05a744909de4b27f5875fe0d4ed41ce607 runs/astropy-structure.json

# Read the structure and write the file-to-file imports to runs/astropy-dependencies.json.
python build_dependencies.py

# Turn those imports into the text tree the model will receive.
python render_dependency_tree.py runs/astropy-dependencies.json runs/astropy-tree.txt
```

For the two paid diagnoses, use the same terminal and model settings. Each command starts a fresh agent
and saves its own result.

```bash
python baseline.py                               # Original issue
python baseline.py --tree runs/astropy-tree.txt  # Original issue plus the tree
```

LiteLLM estimates the cost from OpenAI’s token counts and the model’s prices.
mini-SWE-agent saves each run’s estimate in USD under `info.model_stats.instance_cost`. The script also prints it.
Add both estimates for the case total. Each run allows up to 9 calls.
After each call, the agent stops if the estimated total is $0.01 or more.

Open the two JSON files printed by the commands. Compare their `info.submission`
texts side by side.

Todo: comparison step
