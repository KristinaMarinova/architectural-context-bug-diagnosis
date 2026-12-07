# Independent manual review

The fixed sample contains 10 of the 49 non-pilot bugs, selected with seed 42 before inspecting outcomes. See [manifest](../manual-sample.json). Both researchers review the same 60 attempts; 58 contain a submitted diagnosis and 2 do not. Do not replace incomplete cases.

## Procedure

1. Prepare neutral reference evidence per bug: the original issue, developer patch and relevant pre-fix source with file paths and line numbers. Do not use a judge-generated explanation as ground truth. Each packet already includes the original issue, reference patch and links to exact pre-fix source files, extracted from the pinned local benchmark cache. Read those sources; these packets do not yet constitute the source_context bundles required by the judge.
2. Understand the reported symptom and the cause supported by this evidence. A patch can contain changes unrelated to the cause; do not assume every changed line is faulty.
3. Read one diagnosis at a time in the case packets below. These preserve final answers verbatim and contain no judge or human scores. Condition labels are visible: this is independent review, not condition-blind review.
4. In your own assessment sheet, score Correctness Yes only if the answer itself correctly explains the cause; naming a file/function alone is insufficient. Score Clarity Yes when its claimed cause is clearly connected to the reported symptom, even if the cause is wrong. Follow the shared [rubric](../rubric.md).
5. Record a short evidence-based reason for each rating. Leave uncertain ratings blank and explain what evidence is missing. Leave both ratings blank for missing diagnoses; they still count in completion statistics.
6. Freeze both independent assessment files before comparing scores or reading judge outputs. Preserve original ratings, calculate agreement on jointly scorable outputs with explicit denominators, then record disagreements and their resolution separately. Evaluate judge agreement on this same sample, reporting exclusions and unresolved cases.

The blank [sample sheet](../assessment-blank-sample.md) can be copied by the other reviewer without replacing any existing work. Do not read the other reviewer's file first.

## Cases

- [scikit-learn__scikit-learn-26194](scikit-learn__scikit-learn-26194.md)
- [django__django-11477](django__django-11477.md)
- [astropy__astropy-14539](astropy__astropy-14539.md)
- [django__django-13449](django__django-13449.md)
- [django__django-13406](django__django-13406.md)
- [django__django-13401](django__django-13401.md)
- [django__django-11551](django__django-11551.md)
- [django__django-11433](django__django-11433.md)
- [pylint-dev__pylint-7277](pylint-dev__pylint-7277.md)
- [django__django-11299](django__django-11299.md)
