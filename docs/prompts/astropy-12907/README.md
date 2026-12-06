# Astropy pilot prompts

Initial system and user messages from the pilot runs on **16 November 2026**
for SWE-bench Verified case `astropy__astropy-12907`:

- Baseline: [prompt](baseline.md) and [run log](baseline-run.json).
- With dependency tree: [prompt](with-tree.md) and [run log](with-tree-run.json).

Both prompts share the same system instructions and bug report; the second adds
the compact tree. Message text and line endings are preserved, including the
tree's original `…` markers. In each run log, `messages` records the interaction
and Bash results, while `info.submission` contains the final diagnosis.

Both runs used `openai/gpt-6-luna` with mini-SWE-agent `2.4.6`, a **9-call limit**,
**2,400 output tokens per call**, and a **USD 0.01 estimated cost limit** checked
after each call. Both had read-only Bash access to Astropy commit
`d16bfe05a744909de4b27f5875fe0d4ed41ce607` at `/repo` in a
`debian:bookworm-slim` Docker container with networking disabled.

The log copies replace local paths and provider identifiers, and remove billing
metadata and opaque encrypted state. Prompts, commands, results, diagnoses,
settings, timing, and estimated costs are preserved. Each log's `_sanitization`
section records the changes and historical source filename. Current shared
review copies follow the case-based layout:

- [Baseline review log](../../../runs/astropy__astropy-12907/diagnoses/baseline/run-1.json).
- [With-tree review log](../../../runs/astropy__astropy-12907/diagnoses/with-tree/run-1.json).

The frozen sanitized copies in this directory and their recorded source hashes
remain unchanged. Raw originals were removed after verification; the hashes
identify the files before cleaning. Use sanitized logs for evaluation and
analysis, not API replay.

The current runner starts each experiment with fresh messages and mounts only
the Astropy snapshot. These documents are outside that mount. Keep the run logs
out of future prompts and mounted inputs, since they contain previous diagnoses.
