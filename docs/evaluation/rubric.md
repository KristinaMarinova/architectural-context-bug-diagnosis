# Evaluation rubric

Score each criterion **Yes** or **No**. Humans and the LLM judge use the same rules.

| Criterion | Score Yes when… | Evaluator |
| --- | --- | --- |
| Correct file | The first-ranked file matches an agreed bug-related source file from the reference fix. | Automatic |
| Correct function | The first-ranked file and function match an agreed reference target. | Automatic |
| Correctness | Correctly identifies the cause, supported by the bug report, code and reference fix. | Humans + LLM |
| Clarity | The explanation clearly connects its claimed cause to the reported symptom. | Humans + LLM |

A clear explanation can still be wrong, even if it names the right function.

## Review process

- The LLM scores all 300 outputs. We each review the same 60 (10 bugs × 2 setups × 3 runs).
- Fill in the [sample template](assessment-blank-sample.md) independently.
- Report how often our scores match each other and the LLM’s scores.

If evidence is uncertain, leave the affected score blank and explain why in
**Short reasons**. If an output is missing, leave both scores blank and note it.
 
