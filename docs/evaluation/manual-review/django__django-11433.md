# Manual review: django__django-11433

Read the issue, pre-fix code and reference patch before scoring. Do not read other reviewers or judge assessments.

Snapshot and issue: see the saved diagnosis logs under `runs/django__django-11433/diagnoses/`. The reference issue and patch below come from the pinned benchmark; source links point to the pre-fix commit.

## Reference evidence

Repository: `django/django`; pre-fix commit: `21b1d239125f1228e579b1ce8d94d4d5feadd2a6`.

### Original issue

Allow `cleaned_data` to overwrite fields' default values.
Description
	
See comments here: ​https://github.com/django/django/pull/7068/files#r289432409
Currently, when submitting a form, if 'some_field' isn't in the data payload (e.g. it wasn't included in the form, perhaps because its value is derived from another field), and 'some_field' has a default value on the model, it cannot be overwritten with 'self.cleaned_data'.
This does not really follow the paradigm of modifying data in 'cleaned_data'. It requires the user to copy and overwrite the raw data submitted with the form.


### Developer reference patch

```diff
diff --git a/django/forms/models.py b/django/forms/models.py
--- a/django/forms/models.py
+++ b/django/forms/models.py
@@ -48,8 +48,11 @@ def construct_instance(form, instance, fields=None, exclude=None):
             continue
         # Leave defaults for fields that aren't in POST data, except for
         # checkbox inputs because they don't appear in POST data if not checked.
-        if (f.has_default() and
-                form[f.name].field.widget.value_omitted_from_data(form.data, form.files, form.add_prefix(f.name))):
+        if (
+            f.has_default() and
+            form[f.name].field.widget.value_omitted_from_data(form.data, form.files, form.add_prefix(f.name)) and
+            cleaned_data.get(f.name) in form[f.name].field.empty_values
+        ):
             continue
         # Defer saving file-type fields until after the other fields, so a
         # callable upload_to can use the values from other fields.

```

### Pre-fix source files

Open these exact pre-fix files to verify the diagnosis. A changed file is evidence, not automatically the sole faulty location.

- [django/forms/models.py](https://github.com/django/django/blob/21b1d239125f1228e579b1ce8d94d4d5feadd2a6/django/forms/models.py)

## baseline, repetition 1

Status: Submitted


Diagnosis (ranked suspects)

1. **`django/forms/models.py` — `construct_instance()` (lines 41–59; direct cause).** The function first confirms the model field exists in `form.cleaned_data` (lines 41–44), but then independently skips assigning it if it has a model default and the widget reports that its raw value was omitted from the request (lines 49–53). That omission check wins even when form cleaning or `Form.clean()` deliberately changed `cleaned_data[f.name]`. Consequently `save_form_data()` (lines 56–59) never applies the cleaned value, and the instance retains its default. The implementation is making the persistence decision from raw request data rather than from the cleaned value the caller intended to save.

2. **`django/forms/models.py` — `BaseModelForm._post_clean()` (lines 395–401), then `BaseModelForm.save()` (lines 441–462; propagation, not root cause).** `_post_clean()` calls `construct_instance()` during validation; `save()` later saves that same instance. Neither stage restores the skipped cleaned value, so the omission persists through saving.

3. **`django/forms/forms.py` — `_clean_fields()` / `_clean_form()` (lines 380–409; not the faulty code).** These populate `cleaned_data` and allow per-field or form-wide cleaning to replace its values. Their output is valid input for `construct_instance`; the conflict arises when the model-form constructor subsequently disregards it based on the raw-data omission test.

The default-preservation behavior is intentional for an ordinary omitted optional field (documented at `docs/topics/forms/modelforms.txt:339–349`, and tested at `tests/model_forms/tests.py:567–586`). The defect is that the guard at `models.py:51–52` cannot distinguish an untouched omitted value from an intentionally derived/overridden `cleaned_data` value, and skips both. This diagnosis concerns model fields that participate in the ModelForm's construction; fields excluded by the form's `Meta.fields`/`exclude` are separately filtered at `models.py:45–47`.


## baseline, repetition 2

Status: Submitted


Diagnosis (ranked suspects)

1. **`django/forms/models.py` — `construct_instance()` (primary cause), lines 31–64; especially 39–53.** It iterates model fields and, once a field is present in `form.cleaned_data` (line 43), checks whether the model field has a default and the widget reports that the field was omitted from submitted data (lines 49–53). If so, it unconditionally `continue`s instead of calling `save_form_data()` with the cleaned value (lines 59–62). Thus an omitted raw input still blocks a value deliberately added or changed in `cleaned_data`—for example, a derived value set by `Form.clean()`. The model's default (or existing instance value) is left in place and can be saved instead. `_post_clean()` invokes this function at `django/forms/models.py:395–397`, so this affects normal ModelForm validation/save processing.

2. **`django/forms/forms.py` — `_clean_fields()` / `_clean_form()` (context, not root cause), lines 380–409.** These lines show that a field's cleaned value is recorded in `cleaned_data`, and form-wide `clean()` can return/replace that data. That is the supported modification path described in the report; `construct_instance()` subsequently ignores such a value due to the raw-data omission test.

3. **`django/forms/widgets.py` — `Widget.value_omitted_from_data()` (contributing behavior), lines 253–261.** The default implementation defines omission as the field name not being in submitted data. `construct_instance()` treats that fact as sufficient to preserve a model default, without distinguishing an untouched empty cleaned value from a meaningful value supplied by form cleaning.

The defect is therefore the unconditional default-preservation skip in `construct_instance()`: it prioritizes whether the widget received raw input over the final value in `cleaned_data`. The default-preservation behavior is useful when an optional input is genuinely left empty, but it prevents `cleaned_data` from overriding a model default when the field was omitted from the payload.


## baseline, repetition 3

Status: Submitted

Diagnosis

1. **Primary suspect — `django/forms/models.py`, `construct_instance()` (lines 39–53).** It iterates model fields represented in `cleaned_data` (lines 41–43), but then unconditionally preserves a model default whenever `value_omitted_from_data()` says the field was absent from the submitted data (lines 49–53). That test ignores whether the value in `cleaned_data` was explicitly changed by `Form.clean()`. Consequently, for a defaulted field present on the form but omitted from the payload, `construct_instance()` skips `save_form_data()` and leaves the model default (or existing instance value) in place instead of applying the cleaned value. This is the direct cause.

2. **Related failure path — `django/forms/forms.py`, `BaseForm.__getitem__()` (lines 155–165).** If the field is not defined on the form at all but custom cleaning adds its name to `cleaned_data`, the same default-preservation condition in `construct_instance()` evaluates `form[f.name]`; `__getitem__()` raises `KeyError` because that field is absent from `self.fields`. Thus the “not included in the form” variant fails rather than applying the derived cleaned value.

3. **Supporting behavior — `django/forms/widgets.py`, `Widget.value_omitted_from_data()` (lines 260–261).** This correctly reports a missing key as omitted; the problem is using that raw-payload signal as an unconditional reason to ignore a value already present in `cleaned_data`. The default-preservation behavior is intentional for ordinary omitted values: `tests/model_forms/tests.py` lines 567–601 verify model defaults are kept for omitted optional fields, while lines 588–601 cover checkbox omission. Those tests do not cover an explicit `cleaned_data` override, which is why the bug is not caught.

In short: default preservation in `construct_instance()` takes precedence over the cleaned-data paradigm. It needs to distinguish an untouched omitted value from a value deliberately supplied/overridden in `cleaned_data`, and avoid looking up a form field when the field is not part of the form.


## with-tree, repetition 1

Status: Submitted

Diagnosis (ranked suspects)

1. **`django/forms/models.py`, `construct_instance()` — root cause.** At lines 39–43, it checks that a model field has a `cleaned_data` value, but lines 49–53 then skip assigning that value whenever the model field has a default and its widget reports the field omitted from submitted data. Thus a value deliberately added or changed by `ModelForm.clean()` is ignored in precisely this case; the model instance retains its default. `_post_clean()` invokes this construction path at lines 395–396, so the behavior occurs during normal form validation.

2. **`django/forms/forms.py`, `_clean_form()` — supplies the value that is later discarded.** Lines 402–409 call the form-wide `clean()` and retain its returned `cleaned_data`. The intended cleaned value is therefore available to `construct_instance()`; the issue is not loss during cleaning, but the later POST-presence guard taking precedence over it.

3. **`django/forms/widgets.py`, `Widget.value_omitted_from_data()` — omission signal used by the guard.** Lines 260–261 return true when the field name is absent from `data` (file inputs use the analogous files check at 387–388). `construct_instance()` treats this as a reason to preserve the model default without distinguishing an unmodified missing value from one explicitly supplied in `cleaned_data`.

The default-preservation behavior is useful for ordinary omitted fields, but the implementation tests raw request presence rather than whether the cleaned value should be applied. That is why overriding the raw submitted data appears necessary. The targeted correction belongs in `construct_instance()`’s default/omitted-data condition, while preserving the intended default behavior for genuinely omitted, unmodified fields. Supporting example defaults are in `tests/model_forms/models.py:97–102`; existing omission behavior is covered in `tests/model_forms/tests.py:567–585`.


## with-tree, repetition 2

Status: Submitted

Diagnosis (ranked suspects)

1. **`django/forms/models.py`, `construct_instance()` (lines 31–64) — primary cause.** The function takes values from `form.cleaned_data` (line 39), and fields with a cleaned value pass the initial eligibility checks (lines 41–48). But lines 49–53 unconditionally skip a model field with a default whenever its widget reports that the field was omitted from the submitted data. That decision is based on raw request data, not on whether `cleaned_data` has since been deliberately set or changed by `clean()`. Consequently the `save_form_data()` calls at lines 59–62 never apply the derived/overridden cleaned value, leaving the model default in place.

2. **`django/forms/forms.py`, `BaseForm.__getitem__()` (lines 155–169) — related failure for a field absent from the form.** If custom cleaning inserts a model field that is not among the form’s declared fields into `cleaned_data`, `construct_instance()` reaches `form[f.name]` in its default guard (models.py line 52). `__getitem__()` only looks up `self.fields` and raises `KeyError` when the field is absent (forms.py lines 157–165). Thus the same guard also prevents the “derived field not included in the form” case from being handled successfully.

3. **`django/forms/models.py`, `BaseModelForm._post_clean()` (lines 379–403) — execution path, not the underlying defect.** `_post_clean()` invokes `construct_instance()` at line 396, so the faulty guard runs during normal ModelForm validation and instance construction. The direct correction belongs in `construct_instance()`; the existing default behavior (e.g. tests/model_forms/tests.py lines 567–587) still needs to be preserved for genuinely omitted, unmodified optional fields.


## with-tree, repetition 3

Status: Submitted

Diagnosis

1. **`django/forms/models.py` — `construct_instance()` (primary suspect), lines 39–53 and 59.** The function correctly finds model fields present in `form.cleaned_data` (lines 41–43), but then unconditionally skips assignment when a model field has a default and its widget reports the field omitted from submitted data (lines 49–53). That omission check takes precedence over the cleaned value, so a value inserted or changed in `clean()` is never passed to `save_form_data()` at line 59. On a new form, `BaseModelForm.__init__()` has already created the instance (lines 285–287), so leaving the assignment undone preserves the model’s default. The guard’s comment confirms its intent was to preserve defaults for omitted POST inputs, but it wrongly treats an omitted input as authoritative even when `cleaned_data` explicitly has a value.

2. **`django/forms/forms.py` — `BaseForm.__getitem__()`, lines 155–169 (related edge case).** The omission check in `construct_instance()` obtains the widget via `form[f.name]`. If a model field was not included in the form but was added to `cleaned_data` by custom cleaning, that lookup raises `KeyError` rather than allowing the value to be applied. `BaseForm._clean_form()` accepts the dictionary returned by `clean()` as `cleaned_data` (lines 402–409), so custom-added entries can reach `construct_instance()`.

3. **`django/forms/models.py` — `BaseModelForm._post_clean()`, lines 395–403 (call path).** This calls `construct_instance()` during form validation, which is where the bad skip (or missing-form-field lookup) occurs; it is not a save-time issue.

**Cause:** `construct_instance()` uses presence in raw POST/FILES as the condition for applying a model field, despite having a cleaned value for that field. Thus derived/overridden `cleaned_data` cannot override a model default when the input was omitted; if the field is absent from `form.fields`, the widget lookup can fail outright. The omission safeguard should not suppress an explicitly supplied cleaned value.

