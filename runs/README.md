# Saved experiment runs

Each case keeps its own artifacts:

- `maps/tree.txt` and `timing.json`: the supplied map and preparation timings.
- `diagnoses/<condition>/run-N.json`: sanitized interactions and final diagnoses,
  including attempts that reached the call limit.
- `evaluation/reference.json`: bug report, reference fix, and pre-fix source.
- `evaluation/<model>/<condition>/run-N.json`: saved judge assessments.

Cleaned logs are our working records for evaluation and analysis, not API replay
files. Local paths and provider IDs are
replaced; billing metadata and opaque encrypted content are removed. Prompts,
readable outputs, settings, usage, costs, and scores are otherwise preserved.

Raw originals were removed after verifying that the research data was preserved.
`_sanitization.source_sha256` and older judge `run_sha256` values identify files
before cleaning, not the current files. Large `structure.json` and
`dependencies.json` files stay local and can be regenerated.

Clean and review new logs before staging them; `.gitignore` filters paths,
not sensitive content. Read judge assessments only after recording human ratings.
