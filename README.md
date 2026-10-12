# Architectural Context for Finding Bugs with LLMs

Neural Code Analysis project by **Kristina Marinova and Stipe Peran**.

We study whether a short explanation of a project's modules and how they work together helps an LLM find and explain bugs.

## The experiment

We will start with **locating reported bugs**, then move to **discovering bugs**:

| Task | Baseline | With architectural context |
| --- | --- | --- |
| Locate a reported bug | Code + issue description | Same inputs + architectural overview |
| Discover bugs | Code, without an issue description | Same code + architectural overview |

We will use code from before each bug was fixed and keep the fixes hidden from the model. Each run starts in a fresh session, with the same model and settings across conditions.

## First steps

1. Choose one or two open-source Python projects with documented bugs and linked fixes.
2. Try a few bugs before selecting the full dataset of around 30 bugs.
3. Prepare architectural overviews without hints about the bugs.
4. Run the localization experiment, then the discovery experiment.

We will compare the answers with documented fixes, review explanations, and investigate additional findings. Findings we cannot confirm will be marked as uncertain.

## Status and documents

Planning stage; no experiment code yet. See the [project proposal](docs/proposal.docx) for the study plan.

- **19 November 2026:** initial results.
- **16 December 2026:** final report.
