# Dependency maps and diagnosis

Run `python3 analysis.py /path/to/architectural-context-bug-diagnosis` with NumPy, SciPy and Matplotlib installed. Supply docs/evaluation/localization-results.json from the audited localization step, the saved runs, assessments and judgeResults. The script reads local data only. Redirect stdout to checks.txt to reproduce the supplementary counts.

From the repository root, use an analysis environment with the packages in [requirements.txt](requirements.txt). The saved localization results allow both analyses to run offline.

```bash
python3 docs/evaluation/analysis/analysis.py . > docs/evaluation/analysis/checks.txt
python3 docs/evaluation/analysis/token_analysis.py . > docs/evaluation/analysis/tokens-checks.txt
```

See [localization rules](../localization.md), [positive audit](../localization-positive-audit.md) and [token analysis](tokens-notes.md). The figures are available as PNG and PDF.

## Table 2

[repetitions.csv](repetitions.csv) reports success rates by repetition and condition. Each rate uses all eligible bugs (50 for completion and files, 46 for functions). Unfinished attempts count as failures. The mean and sample standard deviation (in percentage points, with a divisor of two) describe variation across the three rates. Round both to one decimal place for the table. The paired intervals in [statistics.csv](statistics.csv) measure uncertainty across bugs.

## Exploratory analysis

We averaged three attempts per condition for each bug, then compared the two averages for the same bug. Unsubmitted attempts count as zero for successful localization per attempt. Four bugs lack a pre-fix function target. Among submitted diagnoses, file hits were 134/139 and 137/142, and function hits were 111/128 and 117/132 (baseline and map). The latter descriptive comparison uses different denominators.

In statistics.csv the first three rates are proportions and their differences and intervals are percentage points. Other entries use calls, seconds and estimated USD per attempt. Differences are map minus baseline. Percentile intervals for mean differences use 50,000 paired bootstrap samples of bugs, seed 20261213. Intervals are marginal. Two-sided exact sign tests assess the direction of changes among non-tied bugs, with Holm adjustment across six tests. They test a different quantity from the bootstrap intervals. Bugs may share repositories. Treat results as exploratory given the selected sample, pilot reuse, and parser refinements after inspection.

## Results

Function localization improved for 8 bugs, tied for 35 and declined for 3. The estimated gain of 4.35 percentage points was uncertain (95% CI −1.45 to +10.87). Mean agent time fell by 1.48 seconds per attempt (95% CI −2.38 to −0.51). Only agent time showed a consistent directional difference after adjustment (38 of 50 bugs faster, adjusted p = 0.0018). Timing excludes preparation and may reflect execution order or service latency. Total estimated diagnosis cost increased by 14.6% despite 48 fewer calls.

Map construction took a median of 1.98 seconds across all 50 cases (95.78 seconds total). The missing 26 timings were measured later from the same pre-fix snapshots, and all rebuilt maps matched the saved maps. Each map was reused for three repetitions, so count its preparation time once per bug, or divide it by three when reporting time per attempt.

The judge rated 139/139 and 140/142 submitted explanations correct, and all 281 clear. Both reviewers agreed on all 58 available sampled diagnoses. The judge agreed on 57/58 correctness and 58/58 clarity ratings but missed the only human-rated incorrect diagnosis. There were no human-rated unclear examples. These data provide little evidence of the judge's ability to detect poor explanations. Disclose AI assistance in reviewing Stipe's ratings. The saved agreement may differ from unaided independent agreement.
