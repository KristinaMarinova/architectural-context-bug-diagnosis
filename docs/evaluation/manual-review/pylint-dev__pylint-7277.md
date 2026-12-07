# Manual review: pylint-dev__pylint-7277

Read the issue, pre-fix code and reference patch before scoring. Do not read other reviewers or judge assessments.

Snapshot and issue: see the saved diagnosis logs under `runs/pylint-dev__pylint-7277/diagnoses/`. The reference issue and patch below come from the pinned benchmark; source links point to the pre-fix commit.

## Reference evidence

Repository: `pylint-dev/pylint`; pre-fix commit: `684a1d6aa0a6791e20078bc524f97c8906332390`.

### Original issue

`pylint` removes first item from `sys.path` when running from `runpy`.
### Bug description

This is the line where the first item from sys.path is removed.
https://github.com/PyCQA/pylint/blob/ce7cccf96454fb6e286e4a8f38919733a0f28f44/pylint/__init__.py#L99

I think there should be a check to ensure that the first item is `""`, `"."` or `os.getcwd()` before removing.

### Configuration

_No response_

### Command used

```shell
Run programmatically to repro this, using this code:

import sys
import runpy

sys.path.insert(0, "something")

runpy.run_module('pylint', run_name="__main__", alter_sys=True)
```


### Pylint output

```shell
When using pylint extension which bundles the libraries, the extension add them to sys.path depending on user settings. Pylint removes the first entry from sys path causing it to fail to load.
```


### Expected behavior

Check if  `""`, `"."` or `os.getcwd()` before removing the first item from sys.path

### Pylint version

```shell
pylint 2.14.5
```


### OS / Environment

_No response_

### Additional dependencies

_No response_


### Developer reference patch

```diff
diff --git a/pylint/__init__.py b/pylint/__init__.py
--- a/pylint/__init__.py
+++ b/pylint/__init__.py
@@ -96,9 +96,10 @@ def modify_sys_path() -> None:
       if pylint is installed in an editable configuration (as the last item).
       https://github.com/PyCQA/pylint/issues/4161
     """
-    sys.path.pop(0)
-    env_pythonpath = os.environ.get("PYTHONPATH", "")
     cwd = os.getcwd()
+    if sys.path[0] in ("", ".", cwd):
+        sys.path.pop(0)
+    env_pythonpath = os.environ.get("PYTHONPATH", "")
     if env_pythonpath.startswith(":") and env_pythonpath not in (f":{cwd}", ":."):
         sys.path.pop(0)
     elif env_pythonpath.endswith(":") and env_pythonpath not in (f"{cwd}:", ".:"):

```

### Pre-fix source files

Open these exact pre-fix files to verify the diagnosis. A changed file is evidence, not automatically the sole faulty location.

- [pylint/__init__.py](https://github.com/pylint-dev/pylint/blob/684a1d6aa0a6791e20078bc524f97c8906332390/pylint/__init__.py)

## baseline, repetition 1

Status: Submitted


Diagnosis (most likely first):

1. **`pylint/__init__.py`, `modify_sys_path()` — root cause** ([lines 80–100](pylint/__init__.py#L80-L100)). The function documents that the first `sys.path` entry “will always be either `""` or the working directory” (lines 89–90), then unconditionally executes `sys.path.pop(0)` (line 99). That assumption is not true for programmatic callers that prepend paths. With `sys.path.insert(0, "something")`, the first entry is a caller-provided import path, not the current-directory entry pylint intends to strip, so pylint removes the caller’s path and later imports can fail. `runpy.run_module(..., alter_sys=True)` does not make that prepended entry the cwd; it simply reaches pylint’s module entry point with the modified path intact.

2. **`pylint/__main__.py`, module entry point — trigger** ([lines 7–10](pylint/__main__.py#L7-L10)). Running pylint as a module imports `pylint`, calls `pylint.modify_sys_path()` unconditionally, and then invokes the linter. Thus the unsafe removal happens in the reported `runpy` scenario before the linter runs.

3. **`tests/test_self.py`, `test_modify_sys_path()` — coverage gap** ([lines 745–815](tests/test_self.py#L745-L815)). The cases exercise first entries that are the cwd or `""` (for example lines 756–760 and 780–784), and assert removal. They do not cover a non-cwd first entry such as `"something"`, so they preserve the invalid assumption rather than detecting this regression.

The suggested guard is appropriate: remove the first element only when it represents the cwd (`""`, `"."`, or the cwd path). The subsequent `PYTHONPATH` handling at lines 100–105 also relies on positional assumptions after that removal, so it should be reviewed alongside the guard; the reported direct failure, however, is the unconditional `pop(0)` at line 99.


## baseline, repetition 2

Status: Submitted

Diagnosis (ranked suspects)

1. **`pylint/__init__.py`, `modify_sys_path()` — root cause (lines 80–105).** The function is intended to remove the current working directory to avoid shadow imports (lines 83–87), but unconditionally executes `sys.path.pop(0)` at line 99. Its comment at lines 89–90 assumes the first entry is always `""` or the working directory; that assumption fails when a caller prepends another path. In the reported setup, `sys.path.insert(0, "something")` makes `"something"` the first entry, so Pylint removes the caller’s path rather than the cwd entry. The later `PYTHONPATH` handling (lines 100–105) does not validate or correct that first removal.

2. **`pylint/__main__.py` — invocation that triggers the bug (lines 7–10).** Running the package as a module reaches `pylint.modify_sys_path()` before `pylint.run_pylint()`. Thus the path mutation occurs before lint execution. `runpy.run_module(..., alter_sys=True)` does not make the prepended path a cwd entry; the bug is the unconditional mutation in `modify_sys_path()`.

3. **`tests/test_self.py`, `test_modify_sys_path()` — missing regression coverage (lines 745–815).** Existing cases put `cwd` or `""` first (for example lines 756, 780, and 811), and assert that the first entry is removed. They do not test a non-cwd first entry such as `"something"`, so they encode the invalid assumption without catching this case.

**Cause:** `modify_sys_path()` removes by position rather than checking that `sys.path[0]` represents the cwd. It should only remove that entry when it is `""`, `"."`, or the cwd (with the appropriate path normalization); otherwise it should preserve it. The expected failure is loss of the caller/extension-provided import path, which can then make bundled libraries unavailable.


## baseline, repetition 3

Status: Submitted


Diagnosis (ranked suspects)

1. **`pylint/__init__.py`, `modify_sys_path()` — direct cause (`80–105`, especially line 99).** The function documents that the first `sys.path` entry “will always be either `""` or the working directory” (lines 89–90), then unconditionally executes `sys.path.pop(0)` (line 99). That assumption is false when Pylint is run inside an already-running process whose caller has customized `sys.path`. In the reported reproduction, `sys.path.insert(0, "something")` makes that custom entry first; `runpy.run_module(..., alter_sys=True)` runs Pylint without making the entry the current directory, so `modify_sys_path()` deletes `"something"`. If the caller relies on it for bundled libraries, later imports can fail. The additional conditional pops at lines 102–105 also rely on the expected path layout, but the unconditional first pop is the reported failure.

2. **`pylint/__main__.py`, module entry point — trigger (`7–10`).** Executing Pylint as a module imports `pylint` and calls `pylint.modify_sys_path()` unconditionally at line 9 before starting the linter. Thus the unsafe path mutation happens for the `runpy` invocation as well as for ordinary `python -m pylint` execution.

3. **`tests/test_self.py`, `test_modify_sys_path()` — coverage gap (`746–815`).** The existing cases initialize the leading entry as the current directory or `""` (for example, lines 756–757 and 780–782), and assert that it is removed. They do not test a non-CWD first entry such as `"something"`, so they encode the normal command-line assumption without catching the programmatic invocation bug.

The fix should only remove the leading entry when it represents the current directory (such as `""`, `"."`, or the cwd, accounting for the intended path semantics); otherwise it must preserve that caller-provided entry.


## with-tree, repetition 1

Status: Submitted


Diagnosis (ranked suspects)

1. **`pylint/__init__.py`, `modify_sys_path()` — primary cause (lines 80–105).** The function documents that the first `sys.path` entry “will always be either `""` or the working directory” (lines 89–90), then unconditionally executes `sys.path.pop(0)` at line 99. That assumption is false when Pylint is invoked through `runpy` in a process whose path was already customized: in the reported sequence, `"something"` is at index 0, so it is removed regardless of whether it represents the current directory. If that entry is the bundled library location, later imports can fail. The subsequent `PYTHONPATH`-colon handling at lines 100–105 can also pop additional entries based on assumed path positions, but the unconditional first pop is the direct cause described.

2. **`pylint/__main__.py`, module entry point — trigger (lines 7–10).** Importing/running the package as `__main__` calls `pylint.modify_sys_path()` immediately (line 9), before `pylint.run_pylint()` (line 10). Thus the unsafe removal occurs on the `runpy.run_module('pylint', run_name="__main__", alter_sys=True)` path as well as normal module execution.

3. **`tests/test_self.py`, `test_modify_sys_path()` — coverage gap (lines 745–815).** The tests exercise leading `cwd` and `""` entries and expected removals (for example, lines 756–766 and 780–785), but do not cover an unrelated/custom leading entry that must be retained. The tests therefore encode the same assumption as the implementation rather than catching the runpy/custom-path case.

In short, `modify_sys_path()` treats index 0 as the interpreter’s current-directory entry without verifying its value. In the reported run, index 0 is instead a caller-provided `sys.path` entry, so the unconditional `pop(0)` deletes a path Pylint needs. The guard proposed in the report addresses this root cause: remove the entry only when it is actually the current-directory representation (`""`, `"."`, or the cwd), while preserving unrelated leading entries.


## with-tree, repetition 2

Status: Submitted

Ranked suspects

1. `pylint/__init__.py`, `modify_sys_path()` (lines 80–105), especially line 99 — primary cause. Its docstring says the first entry “will always be either” `""` or the working directory (lines 89–90), but the implementation does not check that invariant before `sys.path.pop(0)`. In the reported setup, `sys.path[0] == "something"`, so that valid caller-supplied entry is removed. The subsequent PYTHONPATH handling at lines 100–105 also assumes the path has already had its launch-directory entry removed, and can then remove another entry based on fixed indexes.

2. `pylint/__main__.py`, module entrypoint (lines 7–10) — trigger, not the faulty operation. Running the package as `__main__` calls `pylint.modify_sys_path()` unconditionally at line 9, so `runpy.run_module("pylint", run_name="__main__", alter_sys=True)` reaches the destructive pop. The mutation itself is in `modify_sys_path()`.

3. `tests/test_self.py`, `test_modify_sys_path()` (lines 745–815) — coverage gap. Its cases exercise paths whose first item is the cwd or `""` (for example lines 756–760 and 780–784); it does not cover a non-cwd first entry such as `"something"`, which would expose the missing guard.

Cause: `modify_sys_path()` is intended to prevent imports from the current working directory shadowing stdlib or Pylint modules (docstring lines 83–87), but treats the usual `python -m` `sys.path[0]` convention as guaranteed. `runpy` with `alter_sys=True` does not make an arbitrary pre-existing `sys.path[0]` become the cwd entry, so the unconditional `pop(0)` deletes the extension/application path. The reported fix direction is appropriate: only remove the first item when it denotes the launch cwd (`""`, `"."`, or `os.getcwd()`), and ensure the later index-based removals remain correct if that condition is false.


## with-tree, repetition 3

Status: Submitted

Diagnosis (ranked suspects)

1. **`pylint/__init__.py`, `modify_sys_path()` — root cause (lines 80–105).** The function documents that the first `sys.path` entry “will always be either `""` or the working directory” (lines 89–90), then unconditionally executes `sys.path.pop(0)` (line 99). That assumption does not hold when Pylint is invoked through `runpy` with a caller-provided path at index 0. In the reported setup, the entry `"something"` is therefore deleted even though it is not the current-directory entry. The later `PYTHONPATH` handling (lines 100–105) does not validate or restore it. This explains why an extension/library made available through that entry can no longer be imported.

2. **`pylint/__main__.py`, module entry point — trigger (lines 7–10).** Executing the package as `__main__` calls `pylint.modify_sys_path()` unconditionally at line 9, so the unsafe removal happens before `run_pylint()` at line 10.

3. **`tests/test_self.py`, `test_modify_sys_path()` — coverage gap (lines 745–815).** Existing cases expect removal when the first entry is the mocked cwd or `""` (for example lines 756–760 and 780–784). They do not cover an unrelated first entry such as `"something"`, so they preserve the function’s assumption without catching the `runpy` case.

The defect is the unconditional index-zero removal, not the extension import itself. The removal should be conditional on the first entry actually representing the current directory (as the report suggests); otherwise caller-provided `sys.path` entries must be retained.

