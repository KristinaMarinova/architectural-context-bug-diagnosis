# Manual review: scikit-learn__scikit-learn-26194

Read the issue, pre-fix code and reference patch before scoring. Do not read other reviewers or judge assessments.

Snapshot and issue: see the saved diagnosis logs under `runs/scikit-learn__scikit-learn-26194/diagnoses/`. The reference issue and patch below come from the pinned benchmark; source links point to the pre-fix commit.

## Reference evidence

Repository: `scikit-learn/scikit-learn`; pre-fix commit: `e886ce4e1444c61b865e7839c9cff5464ee20ace`.

### Original issue

Thresholds can exceed 1 in `roc_curve` while providing probability estimate
While working on https://github.com/scikit-learn/scikit-learn/pull/26120, I found out that something was odd with `roc_curve` that returns a threshold greater than 1. A non-regression test (that could be part of `sklearn/metrics/tests/test_ranking.py`) could be as follow:

```python
def test_roc_curve_with_probablity_estimates():
    rng = np.random.RandomState(42)
    y_true = rng.randint(0, 2, size=10)
    y_score = rng.rand(10)
    _, _, thresholds = roc_curve(y_true, y_score)
    assert np.logical_or(thresholds <= 1, thresholds >= 0).all()
```

The reason is due to the following:

https://github.com/scikit-learn/scikit-learn/blob/e886ce4e1444c61b865e7839c9cff5464ee20ace/sklearn/metrics/_ranking.py#L1086

Basically, this is to add a point for `fpr=0` and `tpr=0`. However, the `+ 1` rule does not make sense in the case `y_score` is a probability estimate.

I am not sure what would be the best fix here. A potential workaround would be to check `thresholds.max() <= 1` in which case we should clip `thresholds` to not be above 1.


### Developer reference patch

```diff
diff --git a/sklearn/metrics/_ranking.py b/sklearn/metrics/_ranking.py
--- a/sklearn/metrics/_ranking.py
+++ b/sklearn/metrics/_ranking.py
@@ -1016,10 +1016,10 @@ def roc_curve(
         Increasing true positive rates such that element `i` is the true
         positive rate of predictions with score >= `thresholds[i]`.
 
-    thresholds : ndarray of shape = (n_thresholds,)
+    thresholds : ndarray of shape (n_thresholds,)
         Decreasing thresholds on the decision function used to compute
         fpr and tpr. `thresholds[0]` represents no instances being predicted
-        and is arbitrarily set to `max(y_score) + 1`.
+        and is arbitrarily set to `np.inf`.
 
     See Also
     --------
@@ -1036,6 +1036,10 @@ def roc_curve(
     are reversed upon returning them to ensure they correspond to both ``fpr``
     and ``tpr``, which are sorted in reversed order during their calculation.
 
+    An arbritrary threshold is added for the case `tpr=0` and `fpr=0` to
+    ensure that the curve starts at `(0, 0)`. This threshold corresponds to the
+    `np.inf`.
+
     References
     ----------
     .. [1] `Wikipedia entry for the Receiver operating characteristic
@@ -1056,7 +1060,7 @@ def roc_curve(
     >>> tpr
     array([0. , 0.5, 0.5, 1. , 1. ])
     >>> thresholds
-    array([1.8 , 0.8 , 0.4 , 0.35, 0.1 ])
+    array([ inf, 0.8 , 0.4 , 0.35, 0.1 ])
     """
     fps, tps, thresholds = _binary_clf_curve(
         y_true, y_score, pos_label=pos_label, sample_weight=sample_weight
@@ -1083,7 +1087,8 @@ def roc_curve(
     # to make sure that the curve starts at (0, 0)
     tps = np.r_[0, tps]
     fps = np.r_[0, fps]
-    thresholds = np.r_[thresholds[0] + 1, thresholds]
+    # get dtype of `y_score` even if it is an array-like
+    thresholds = np.r_[np.inf, thresholds]
 
     if fps[-1] <= 0:
         warnings.warn(

```

### Pre-fix source files

Open these exact pre-fix files to verify the diagnosis. A changed file is evidence, not automatically the sole faulty location.

- [sklearn/metrics/_ranking.py](https://github.com/scikit-learn/scikit-learn/blob/e886ce4e1444c61b865e7839c9cff5464ee20ace/sklearn/metrics/_ranking.py)

## baseline, repetition 1

Status: Submitted

Diagnosis (ranked suspects)

1. **Root cause — `sklearn/metrics/_ranking.py`, `roc_curve` (lines 1082–1086).** After adding the initial `(fpr, tpr) = (0, 0)` point, the code constructs its threshold as `thresholds[0] + 1` (line 1086). `_binary_clf_curve` supplies actual distinct observed scores in descending order (lines 798–821), so `thresholds[0]` is the maximum observed score. For probability scores below 1, adding one can produce a value above 1; e.g. a maximum of 0.9 yields a synthetic first threshold of 1.9. This threshold is only a sentinel for the no-predictions endpoint, not an estimated probability.

2. **Related contract/documentation — `roc_curve` docstring in the same file (lines 1019–1022).** It explicitly describes the first threshold as “arbitrarily set to `max(y_score) + 1`.” That convention explains the behavior, but is not suitable as a bounded probability threshold. Since the function also accepts unbounded confidence/decision scores (lines 988–992), clipping all thresholds to 1 would be incorrect and could change the represented operating point. A scale-independent sentinel such as `np.inf` is the robust way to represent no predicted instances; the ROC rates remain unchanged. The sentinel should not be expected to lie in [0, 1].

3. **Tests to update/add — `sklearn/metrics/tests/test_ranking.py`.** Existing hard-coded sentinel expectations are 2.0 at lines 416–427, so a change to an infinite sentinel requires updating those expectations. A probability regression should verify the actual observed-score thresholds are within the score range and handle the initial no-predictions sentinel separately (or explicitly expect infinity). The proposed assertion uses `logical_or(thresholds <= 1, thresholds >= 0)`, which is true for every real number and therefore cannot catch this bug; use `logical_and` for a bounded-range check, while accounting for the sentinel.

The defect is therefore in the synthetic threshold construction in `roc_curve`, not in score sorting or probability handling. No repository files were changed.


## baseline, repetition 2

Status: Submitted


Diagnosis (ranked suspects)

1. **`sklearn/metrics/_ranking.py`, `roc_curve` — root cause** (lines 973–975, especially 1082–1086). `roc_curve` gets the observed distinct score thresholds from `_binary_clf_curve` (lines 798–821), prepends the `(fpr, tpr) = (0, 0)` point, and sets its threshold to `thresholds[0] + 1` (line 1086). For scores in `[0, 1]`, that synthetic threshold is greater than 1 (e.g. a maximum score of 1 yields a threshold of 2). It is an artificial “predict no samples” sentinel, not a probability estimate.

2. **`sklearn/metrics/_ranking.py`, `roc_curve` documentation** (lines 1019–1022). The docstring explicitly describes the first threshold as representing no predicted instances and being arbitrarily set to `max(y_score) + 1`; the implementation follows that documented behavior. The discrepancy is that callers may interpret every returned threshold as a probability-domain cutoff, even though the first is synthetic.

3. **`sklearn/metrics/tests/test_ranking.py`, existing ROC tests** (lines 416–427). These tests explicitly expect initial thresholds of `2.0` when the maximum score is `1.0`, so the current behavior is established by tests as well as implementation. A fix should update these expectations and the docstring.

The proposed test’s `logical_or` condition is ineffective: for any real number, either `threshold <= 1` or `threshold >= 0` is true. Changing it to `logical_and` would expose the synthetic threshold, but an assertion that *all* returned thresholds lie in `[0, 1]` is not compatible with representing the no-predictions endpoint using the usual `score >= threshold` rule. Clipping the sentinel to 1 is incorrect when an observed score is 1: that threshold includes those samples and no longer represents `(0, 0)`. A semantically clearer implementation is to use `np.inf` for the no-predictions sentinel and document/test that special value; it remains outside the probability range but cannot match a finite score. The ordinary score-derived thresholds for probability estimates remain in `[0, 1]`.


## baseline, repetition 3

Status: Submitted

Diagnosis

1. **Primary: `sklearn/metrics/_ranking.py`, `roc_curve` (lines 1082–1086).** The point `(fpr, tpr) = (0, 0)` is prepended at lines 1082–1085, and line 1086 fabricates its threshold as `thresholds[0] + 1`. For probability scores whose maximum is below 1, this produces a threshold above 1. The value is not derived from a probability model; it is a convenient finite sentinel intended to be greater than every observed score, so no sample is predicted positive at that point. `_binary_clf_curve` returns the observed distinct scores (lines 798–821), and `roc_curve` does not establish that its scores are probabilities: its docs explicitly allow confidence values and decision-function scores (lines 988–991).

2. **Supporting/API evidence: the `roc_curve` documentation and existing tests.** The return docs explicitly call the first threshold arbitrary and specify `max(y_score) + 1` (lines 1019–1022); the example itself shows a threshold of 1.8 for scores with maximum 0.8 (lines 1053–1059). `test_roc_curve_drop_intermediate` also expects 2.0 when the maximum score is 1.0 (test file lines 416–427). Thus the behavior follows the current documented contract, even though the finite sentinel is outside the natural range of probability estimates.

3. **Regression-test location: `sklearn/metrics/tests/test_ranking.py`.** The suggested test belongs with the existing ROC tests around lines 192–235 or 416–430, but its assertion is incorrect: `logical_or(thresholds <= 1, thresholds >= 0)` is true for every finite real threshold (and is not a range check). A range check requires `logical_and`. Also, if the requirement is that *every* returned threshold for probabilities lie in `[0, 1]`, the empty-prediction point needs special consideration: when a score equals 1, no threshold in `[0, 1]` can satisfy `score >= threshold` for zero predicted positives. Simply clipping the sentinel to 1 would then make that first ROC point inconsistent with its threshold.

**Cause / recommendation:** The root cause is the hard-coded `+ 1` sentinel, not sorting or the ROC-count calculation. Replacing the synthetic threshold with a sentinel such as `np.inf` would correctly represent “no finite score passes the threshold” for arbitrary scores and avoid choosing a potentially insufficient numeric offset; it would, however, not meet a literal all-thresholds-in-[0, 1] assertion. If that probability-domain guarantee is the desired API, the treatment of the initial `(0, 0)` point must be specified separately rather than clipping it blindly. Existing documentation and tests would need updating for any sentinel/API change.


## with-tree, repetition 1

Status: Submitted


Diagnosis (ranked suspects)

1. **`sklearn/metrics/_ranking.py`, `roc_curve` — root cause.** The API explicitly permits probability estimates as well as unbounded decision scores (`_ranking.py:988-991`). To add the initial `(fpr, tpr) = (0, 0)` point, `roc_curve` prepends `thresholds[0] + 1` at lines 1082-1086. Since `_binary_clf_curve` returns the actual scores in descending order (`_ranking.py:798-821`), `thresholds[0]` is the maximum score: for probabilities, this sentinel can exceed 1. The docstring already describes it as an arbitrary `max(y_score) + 1` value (`_ranking.py:1019-1022`). This is not a probability threshold corresponding to an observed score; it is an artificial threshold intended to select no samples.

   **Likely fix:** use `np.inf` for this extra threshold, preserving the no-predictions endpoint for finite scores without pretending the sentinel is a score-domain value. Clipping to 1 is unsafe: if an input probability equals 1, the threshold comparison `score >= 1` selects those samples, so the prepended point would no longer represent `(0, 0)`. Also, a test demanding every returned threshold be within `[0, 1]` conflicts with the need for a no-samples sentinel unless it treats the first sentinel separately.

2. **`sklearn/metrics/tests/test_ranking.py`, ROC threshold tests — regression coverage to update/add.** `test_roc_curve_drop_intermediate` currently hard-codes the old sentinel (`[2.0, ...]`) at lines 416-427, so changing the implementation requires updating those expectations. Add probability-score coverage that checks the first threshold is the sentinel (e.g. infinite) and that the remaining score-derived thresholds lie in `[0, 1]`; include a score of exactly 1 to guard against unsafe clipping. Existing endpoint coverage is at lines 206-216.

3. **`_binary_clf_curve` in `_ranking.py` — unlikely to be the bug.** Lines 798-821 sort and return distinct observed scores and counts; the out-of-range value is added afterward by `roc_curve`, not by this helper.

One issue with the proposed test: `np.logical_or(thresholds <= 1, thresholds >= 0)` does **not** assert that thresholds are between 0 and 1; almost every real number satisfies at least one side. Use `AND` for a range check, while separately accounting for the artificial first threshold.


## with-tree, repetition 2

Status: Submitted


Diagnosis (ranked suspects)

1. `sklearn/metrics/_ranking.py`, `roc_curve` — direct cause. The function explicitly permits `y_score` to be probability estimates or decision values (lines 988–991). After prepending the `(0, 0)` point to the rates (lines 1082–1085), it prepends `thresholds[0] + 1` (line 1086). Since `_binary_clf_curve` returns observed scores in descending order (lines 798–811, 821), this synthetic threshold is `max(y_score) + 1`; it exceeds 1 whenever the largest probability is nonnegative. The docstring also records this behavior as `max(y_score) + 1` (lines 1019–1022). It is an artificial “predict no instances” threshold, not a probability, so the issue is the sentinel convention/documentation, not the observed probability thresholds.

   Best fix: use `np.inf` for the prepended threshold, which cannot match any finite score, and update the docstring accordingly. Clipping the sentinel to 1 is unsafe when a score is exactly 1: with the documented `score >= threshold` rule (lines 1011–1013), the top-scoring samples would then be predicted positive and the synthetic point would no longer represent `(0, 0)`.

2. `sklearn/metrics/tests/test_ranking.py`, ROC tests — missing regression coverage. Nearby curve and threshold tests are at lines 192–234 and 416–428. A regression should check the sentinel behavior and the `(0, 0)` endpoint, and—for probability inputs—check observed thresholds separately from that sentinel.

The proposed assertion itself needs correction: `logical_or(thresholds <= 1, thresholds >= 0)` is true for every real-valued threshold, so it cannot detect this bug. A probability-range check would need `logical_and` and should exclude the synthetic first threshold (or explicitly expect it to be infinite).


## with-tree, repetition 3

Status: Submitted


Diagnosis (ranked)

1. **`sklearn/metrics/_ranking.py`, `roc_curve` — primary cause.** The function accepts probability estimates *or* arbitrary confidence/decision scores (`_ranking.py:988–991`). After `_binary_clf_curve` supplies thresholds at observed scores (`:798–821`), `roc_curve` adds the initial `(fpr, tpr) = (0, 0)` point and constructs its threshold as `thresholds[0] + 1` (`:1082–1086`). The docstring explicitly describes this synthetic threshold as `max(y_score) + 1` (`:1019–1022`). Thus, for probabilities whose maximum is near 1, the sentinel exceeds 1. This is not an observed probability threshold; it is a finite sentinel chosen to mean “predict no instances.”

2. **`sklearn/metrics/tests/test_ranking.py`, ROC threshold tests — relevant coverage, not the source.** Existing tests assert the finite sentinel convention, e.g. `[2.0, 1.0, ...]` at lines 416–427. Any change to the sentinel representation needs corresponding test and doc updates. The proposed regression assertion also uses `logical_or`: for any ordinary finite number, `x <= 1 or x >= 0` is true, so it cannot detect an out-of-range threshold. And a blanket `[0, 1]` check is not appropriate for this API, which also supports non-probability scores and needs a no-positive-predictions sentinel.

**Conclusion:** The cause is the arbitrary `+1` sentinel, not the ROC-rate calculation. Clipping it to 1 is unsafe: if the maximum score is 1, threshold 1 predicts samples with score 1, so it no longer represents the initial `(0, 0)` point. A principled fix is to use an explicit sentinel such as `np.inf` for that initial point and update the documented contract/tests; observed thresholds should remain the actual score values. The returned thresholds are not generally constrained to `[0, 1]` because `roc_curve` also accepts decision scores.

