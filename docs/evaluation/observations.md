# Experiment observations

6 December 2026 · Kristina's 25 cases, including pilot `astropy__astropy-12907`.

| Condition | Attempts | Submitted diagnoses | Reached the 9-call limit |
| --- | ---: | ---: | ---: |
| Without map | 75 | 69 | 6 |
| With map | 75 | 73 | 2 |
| Total | 150 | 142 | 8 |


| Condition | Submitted a diagnosis | Completion rate |
|---|---:|---:|
| Without map | 69/75 | 92.0% |
| With map | 73/75 | 97.3% |

**977 API calls; estimated diagnosis cost: $0.528.**

The eight incomplete attempts reached the nine-call limit:
- Django 11740: baseline run 1.
- Django 12143: baseline run 3.
- Matplotlib 21568: baseline run 3.
- Astropy 14598: all three baseline runs, plus with-map runs 1 and 3.
