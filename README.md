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

Set `OPENAI_API_KEY` in your local shell without committing it, then run
`python baseline.py`. This uses the API billing associated with your key.
In an IDE, select `.venv/bin/python` as the interpreter.
