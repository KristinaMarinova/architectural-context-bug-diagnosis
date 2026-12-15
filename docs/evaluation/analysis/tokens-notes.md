# Token usage and diagnosis cost

Run `python3 token_analysis.py /path/to/repository` with Matplotlib installed. The script reads saved diagnoses and writes the token summaries, checks, and figures. It makes no model calls. Judge usage and map preparation are not included.

The comparison covers all 50 bugs, with 150 attempts per condition, including unfinished attempts. Usage is available for all 1,970 calls. Four calls with tool-call formatting errors store it inside the saved API response instead of the normal usage field. The reader uses either record once. If usage is genuinely missing, the script reports it and excludes that bug from both conditions in the paired comparison. It does not fill missing records with zero tokens.

Input includes repeated context at each step. Cache reads and writes are subsets of input, and reasoning is a subset of output. Logged call costs reconcile with each run estimate. The component breakdown reproduces the saved cost estimates for all calls. These estimates are not billing statements.

Mean first-call input grows from 652 to 10,343 tokens. Total input rises by 82.0%, with the cache read share rising from 72.9% to 84.6%. Output falls by 7.9% and reasoning by 11.7%. Total tokens rise by 79.3%.

First-call costs increase by $0.06687 of the $0.07773 net cost increase (86.0%). Later calls together cost $0.51670 without the map and $0.52756 with it. Total diagnosis costs are $0.53176 and $0.60948, an increase of 14.6%. These are descriptive differences, not causal estimates.
