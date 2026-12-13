# Top-1 bug localization

Run from the repository root with the project environment active.

```bash
python -m src.localization --download --output docs/evaluation/localization-results.json
```

This reads the pinned benchmark and saved diagnoses. The optional download flag fetches only missing pre-fix source files from GitHub into the ignored data/localization cache. An offline run can use --arrow PATH to the pinned test split and omit --download when all sources are available. No inference is required.

## Scoring rules

- Read the first numbered suspect (or the primary suspect in an unnumbered diagnosis). Extract its first Python path and function candidate before comparing them to the patch. Later suspects receive no credit. A shared file heading is supported.
- Use existing Python source files in the developer patch as proxy targets. The separate test patch is excluded. Accept any matching path in a multi-file fix.
- Map removed lines and pure insertions to the innermost pre-fix Tree-sitter function. Pure insertions must fall inside the original function span. Validate the old-side hunk against the snapshot. If the reported position differs, require a unique exact context match. This occurred for Sphinx 7462.
- Require the correct file and function. A shorter function name must be unambiguous among qualified names in the file. A class alone does not count. For nested definitions an outer function alone does not match the inner function.
- Missing diagnoses have null scores. Report completion separately. Four cases have no identifiable pre-fix function in the changed lines (Django 13449 and 16082, pytest 5262, SymPy 14976). Exclude these from function accuracy only. All submitted diagnoses yielded a file path in this dataset.
- The output includes per-case targets, excerpts and parsed predictions for inspection. Review ambiguous free-text predictions and multi-target patches before finalizing results. Patch overlap is a proxy for localization. A valid diagnosis may identify another location in the same causal chain.

## Descriptive results

| Metric | Baseline | With map |
| --- | ---: | ---: |
| Submitted / attempted | 139/150 | 142/150 |
| File hits / submitted | 134/139 | 137/142 |
| Function hits / eligible submitted | 111/128 | 117/132 |
| File hits / attempted | 134/150 | 137/150 |
| Function hits / eligible attempted | 111/138 | 117/138 |

All ten file misses occur in two cases (Django 11477 and xarray 3677). The 300 attempts are repeated observations on 50 bugs. Use paired comparisons by bug for inference.

## Audit of the original 34 Top-1 function misses

B denotes baseline and W denotes with-tree. The number is the repetition.
All 10 file misses are also function misses. The review compared saved first-ranked
suspects with the pre-fix patch targets. It did not re-grade explanation quality.
The parsing rule was refined after inspecting these data. Only the two Sphinx
predictions below changed on rescoring all 300 attempts.

| Case | Attempts | Finding |
| --- | --- | --- |
| Sphinx 7462 | W2, W3 | Parser error corrected. Both explicitly name the nested unparse() inside _parse_annotation(). |
| Sphinx 7462 | B2 | Names the outer function only, despite pointing to the relevant tuple branch. |
| Astropy 7336 | B2, B3 | Names QuantityInput.__call__ and cites the relevant lines but does not explicitly rank its nested wrapper by name. |
| Django 11551 | B1, W1, W3 | Right method name and lines, wrong owner (CheckRegistry or BaseModelAdminChecks instead of ModelAdminChecks). |
| Django 15037 | B2, W1, W2, W3 | Names Command.handle but cites logic in Command.handle_inspection. |
| Django 11477 | B1, B2, W1, W2 | File and function miss. translate_url is ranked first, the patched RegexPattern.match second. |
| xarray 3677 | B1, B2, B3, W1, W2, W3 | File and function miss. Ranks dataset_merge_method in merge.py. The patch normalizes the argument in Dataset.merge in dataset.py before delegation. |
| scikit-learn 13328 | B3, W1, W3 | Ranks the failing gradient operation before HuberRegressor.fit, where the patch enforces dtype. |
| Astropy 14598 | W2 | Card._format_long_image appears before the patched Card._split in the same item. |
| Django 13406 | B2 | QuerySet.__init__ appears before the patched query setter in the same item. |
| Sphinx 9281 | B1, B3 | stringify_signature appears before the patched object_description in the same item. |
| Django 16502 | B1, B2, B3, W2, W3 | ServerHandler is identified, but the first heading specifies handle_one_request or only the class. The patch changes cleanup_headers and adds finish_response. The new method is absent from the pre-fix targets. |

The strict first-function rule leaves 32 misses. Four of those name a patched
function later in the same ranked item. The distinction matters when interpreting
exact name matching as a proxy for a useful diagnosis.
