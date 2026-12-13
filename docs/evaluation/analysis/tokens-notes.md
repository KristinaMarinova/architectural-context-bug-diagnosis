# Token usage and diagnosis cost

Run `python3 token_analysis.py /path/to/repository` with Matplotlib installed. Outputs use local saved diagnoses only. No judge usage or map preparation is included. The run table retains partial observations flagged as excluded. No missing tokens were imputed.

Usage was recorded for 1,966 of 1,970 calls. We excluded both conditions for Django 11477, Django 13195 and scikit-learn 13328 from the paired descriptive token comparison. The remaining 47 bugs contributed 141 attempts per condition, including incomplete attempts. Input includes repeated context at each step. Cache reads and writes are subsets of input and reasoning is a subset of output. Logged call costs reconcile with each run estimate. The component breakdown reproduces saved estimates on all calls with usage data and is not a billing statement.

Mean first-call input grew from 642 to 10,068 tokens. Total input rose by 77.7%, with the cache read share rising from 72.9% to 84.3%. Output fell by 11.0%. First-call costs increased by $0.06099 of the $0.06494 net increase across 47 bugs (93.9%). Later calls combined cost $0.48874 and $0.49269. These are descriptive differences, not causal estimates. Across all 50 bugs, logged diagnosis costs rose by 14.6% vs 12.9% in the subset.
