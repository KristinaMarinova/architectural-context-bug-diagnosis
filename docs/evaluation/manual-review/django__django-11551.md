# Manual review: django__django-11551

Read the issue, pre-fix code and reference patch before scoring. Do not read other reviewers or judge assessments.

Snapshot and issue: see the saved diagnosis logs under `runs/django__django-11551/diagnoses/`. The reference issue and patch below come from the pinned benchmark; source links point to the pre-fix commit.

## Reference evidence

Repository: `django/django`; pre-fix commit: `7991111af12056ec9a856f35935d273526338c1f`.

### Original issue

admin.E108 is raised on fields accessible only via instance.
Description
	 
		(last modified by ajcsimons)
	 
As part of startup django validates the ModelAdmin's list_display list/tuple for correctness (django.admin.contrib.checks._check_list_display). Having upgraded django from 2.07 to 2.2.1 I found that a ModelAdmin with a list display that used to pass the checks and work fine in admin now fails validation, preventing django from starting. A PositionField from the django-positions library triggers this bug, explanation why follows.
from django.db import models
from position.Fields import PositionField
class Thing(models.Model)
 number = models.IntegerField(default=0)
 order = PositionField()
from django.contrib import admin
from .models import Thing
@admin.register(Thing)
class ThingAdmin(admin.ModelAdmin)
 list_display = ['number', 'order']
Under 2.2.1 this raises an incorrect admin.E108 message saying "The value of list_display[1] refers to 'order' which is not a callable...".
Under 2.0.7 django starts up successfully.
If you change 'number' to 'no_number' or 'order' to 'no_order' then the validation correctly complains about those.
The reason for this bug is commit ​https://github.com/django/django/commit/47016adbf54b54143d4cf052eeb29fc72d27e6b1 which was proposed and accepted as a fix for bug https://code.djangoproject.com/ticket/28490. The problem is while it fixed that bug it broke the functionality of _check_list_display_item in other cases. The rationale for that change was that after field=getattr(model, item) field could be None if item was a descriptor returning None, but subsequent code incorrectly interpreted field being None as meaning getattr raised an AttributeError. As this was done after trying field = model._meta.get_field(item) and that failing that meant the validation error should be returned. However, after the above change if hasattr(model, item) is false then we no longer even try field = model._meta.get_field(item) before returning an error. The reason hasattr(model, item) is false in the case of a PositionField is its get method throws an exception if called on an instance of the PositionField class on the Thing model class, rather than a Thing instance.
For clarity, here are the various logical tests that _check_list_display_item needs to deal with and the behaviour before the above change, after it, and the correct behaviour (which my suggested patch exhibits). Note this is assuming the first 2 tests callable(item) and hasattr(obj, item) are both false (corresponding to item is an actual function/lambda rather than string or an attribute of ThingAdmin).
hasattr(model, item) returns True or False (which is the same as seeing if getattr(model, item) raises AttributeError)
model._meta.get_field(item) returns a field or raises FieldDoesNotExist
Get a field from somewhere, could either be from getattr(model,item) if hasattr was True or from get_field.
Is that field an instance of ManyToManyField?
Is that field None? (True in case of bug 28490)
 hasattr get_field field is None? field ManyToMany? 2.0 returns 2.2 returns Correct behaviour Comments 
 True ok False False [] [] [] - 
 True ok False True E109 E109 E109 - 
 True ok True False E108 [] [] good bit of 28490 fix, 2.0 was wrong 
 True raises False False [] [] [] - 
 True raises False True E109 [] E109 Another bug introduced by 28490 fix, fails to check if ManyToMany in get_field raise case 
 True raises True False E108 [] [] good bit of 28490 fix, 2.0 was wrong 
 False ok False False [] E108 [] bad bit of 28490 fix, bug hit with PositionField 
 False ok False True [] E108 E109 both 2.0 and 2.2 wrong 
 False ok True False [] E108 [] bad 28490 fix 
 False raises False False E108 E108 E108 - 
 False raises False True E108 E108 E108 impossible condition, we got no field assigned to be a ManyToMany 
 False raises True False E108 E108 E108 impossible condition, we got no field assigned to be None 
The following code exhibits the correct behaviour in all cases. The key changes are there is no longer a check for hasattr(model, item), as that being false should not prevent us form attempting to get the field via get_field, and only return an E108 in the case both of them fail. If either of those means or procuring it are successful then we need to check if it's a ManyToMany. Whether or not the field is None is irrelevant, and behaviour is contained within the exception catching blocks that should cause it instead of signalled through a variable being set to None which is a source of conflation of different cases.
def _check_list_display_item(self, obj, item, label):
	if callable(item):
		return []
	elif hasattr(obj, item):
		return []
	else:
		try:
			field = obj.model._meta.get_field(item)
		except FieldDoesNotExist:
			try:
				field = getattr(obj.model, item)
			except AttributeError:
				return [
					checks.Error(
						"The value of '%s' refers to '%s', which is not a callable, "
						"an attribute of '%s', or an attribute or method on '%s.%s'." % (
							label, item, obj.__class__.__name__,
							obj.model._meta.app_label, obj.model._meta.object_name,
						),
						obj=obj.__class__,
						id='admin.E108',
					)
				]
		if isinstance(field, models.ManyToManyField):
			return [
				checks.Error(
					"The value of '%s' must not be a ManyToManyField." % label,
					obj=obj.__class__,
					id='admin.E109',
				)
			]
		return []


### Developer reference patch

```diff
diff --git a/django/contrib/admin/checks.py b/django/contrib/admin/checks.py
--- a/django/contrib/admin/checks.py
+++ b/django/contrib/admin/checks.py
@@ -720,33 +720,33 @@ def _check_list_display_item(self, obj, item, label):
             return []
         elif hasattr(obj, item):
             return []
-        elif hasattr(obj.model, item):
+        try:
+            field = obj.model._meta.get_field(item)
+        except FieldDoesNotExist:
             try:
-                field = obj.model._meta.get_field(item)
-            except FieldDoesNotExist:
-                return []
-            else:
-                if isinstance(field, models.ManyToManyField):
-                    return [
-                        checks.Error(
-                            "The value of '%s' must not be a ManyToManyField." % label,
-                            obj=obj.__class__,
-                            id='admin.E109',
-                        )
-                    ]
-                return []
-        else:
+                field = getattr(obj.model, item)
+            except AttributeError:
+                return [
+                    checks.Error(
+                        "The value of '%s' refers to '%s', which is not a "
+                        "callable, an attribute of '%s', or an attribute or "
+                        "method on '%s.%s'." % (
+                            label, item, obj.__class__.__name__,
+                            obj.model._meta.app_label, obj.model._meta.object_name,
+                        ),
+                        obj=obj.__class__,
+                        id='admin.E108',
+                    )
+                ]
+        if isinstance(field, models.ManyToManyField):
             return [
                 checks.Error(
-                    "The value of '%s' refers to '%s', which is not a callable, "
-                    "an attribute of '%s', or an attribute or method on '%s.%s'." % (
-                        label, item, obj.__class__.__name__,
-                        obj.model._meta.app_label, obj.model._meta.object_name,
-                    ),
+                    "The value of '%s' must not be a ManyToManyField." % label,
                     obj=obj.__class__,
-                    id='admin.E108',
+                    id='admin.E109',
                 )
             ]
+        return []
 
     def _check_list_display_links(self, obj):
         """ Check that list_display_links is a unique subset of list_display.

```

### Pre-fix source files

Open these exact pre-fix files to verify the diagnosis. A changed file is evidence, not automatically the sole faulty location.

- [django/contrib/admin/checks.py](https://github.com/django/django/blob/7991111af12056ec9a856f35935d273526338c1f/django/contrib/admin/checks.py)

## baseline, repetition 1

Status: Submitted

Diagnosis (ranked suspects)

1. **Primary cause — `django/contrib/admin/checks.py`, `CheckRegistry._check_list_display_item()` (lines 718–749).** The check first tests `hasattr(obj.model, item)` at line 723. Only if that is true does it call `obj.model._meta.get_field(item)` (lines 724–728); when the test is false, it goes directly to the `admin.E108` branch (lines 738–748). `hasattr()` accesses the class attribute, so a field descriptor that raises `AttributeError` when accessed through the model class makes this test false even though the field is registered in model metadata. Thus `'order'` is incorrectly classified as missing and validation prevents startup. The faulty assumption is that failure to access the class attribute proves the item is not a model field.

2. **Relevant field lookup — `django/db/models/options.py`, `Options.get_field()` (lines 560–583).** This is the metadata lookup that can correctly find a registered field by name, including through `_forward_fields_map` at lines 564–568. The list-display check never reaches it in the failing `hasattr == False` case. This identifies the needed correction: do not gate the metadata lookup on `hasattr`; distinguish “not a class attribute” from “not a field,” and report E108 only if both lookup routes fail. After obtaining a field, the check should still reject `ManyToManyField` with E109.

3. **Regression-test gap — `tests/modeladmin/test_checks.py`, `ListDisplayTests` (lines 467–510).** Existing tests cover a genuinely missing name (479–489), a many-to-many field (491–499), and ordinary valid attributes/fields (501–510), but not a registered field whose descriptor raises on class access. That missing case allows the false E108 regression to go undetected.

The reported `PositionField` behavior matches this control flow: its descriptor is accessible only on an instance, so the class-level `hasattr()` test does not establish that the field is absent. As corroborating evidence that admin field handling can use metadata independently of class attribute access, `django/contrib/admin/utils.py` resolves `_get_non_gfk_field(model._meta, name)` before trying model attributes (lines 315–322). The defect is therefore in the list-display validation’s lookup ordering/gating, not in the field being absent from the model.


## baseline, repetition 2

Status: Submitted

Diagnosis (ranked suspects)

1. **`django/contrib/admin/checks.py`, `ModelAdminChecks._check_list_display_item()` (lines 718–749) — root cause.** The checker first checks whether `item` is callable or an attribute of the `ModelAdmin` (lines 719–722). It then gates model-field lookup behind `hasattr(obj.model, item)` (line 723). If that returns false, execution goes straight to the E108 construction at lines 738–748; `_meta.get_field(item)` at lines 725–726 is never attempted. For the reported `PositionField`, accessing the attribute on the model *class* raises `AttributeError` per the report, so `hasattr()` is false even though the field exists. The checker therefore misclassifies a valid field as missing and blocks startup.

   The intended authoritative lookup is available: `Options.get_field()` returns a registered field or raises `FieldDoesNotExist` (`django/db/models/options.py:560–583`), and normal fields register themselves with `_meta` in `Field.contribute_to_class()` (`django/db/models/fields/__init__.py:726–735`). The bug is the conditional that prevents this lookup—not E108 formatting or startup itself. The checker should attempt `_meta.get_field()` even when class-level attribute access fails, and report E108 only if field lookup and the appropriate attribute fallback both fail; successful field resolution should still allow the ManyToMany check (currently lines 729–736).

2. **`tests/modeladmin/test_checks.py`, `ListDisplayTests` (lines 467–510) — missing regression coverage, not the runtime cause.** Existing tests cover an ordinary missing field (E108), a ManyToMany field (E109), and ordinary valid attributes, but do not cover a registered field whose descriptor raises `AttributeError` on class access. A test for that descriptor behavior would expose this regression.

The call path confirms this is a startup system-check failure: `ModelAdminChecks.check()` invokes `_check_list_display()` ( `django/contrib/admin/checks.py:620–635`), which checks each list item (`:706–716`) and reaches the faulty branch above. Thus a field can work on model instances/admin rows while validation rejects it solely because its descriptor is not safely readable on the model class.


## baseline, repetition 3

Status: Submitted


Diagnosis: `admin.E108` is a false negative in the list-display validator. The validator uses successful class-level attribute lookup as a prerequisite for looking up a model field, so a real field whose descriptor cannot be read from the model class is incorrectly treated as nonexistent.

Ranked suspects / evidence:
1. **`django/contrib/admin/checks.py`, `ModelAdminChecks._check_list_display_item()` — direct cause.** At lines 718–723 it accepts admin attributes, then gates model-field validation on `hasattr(obj.model, item)`. Only inside that branch (lines 724–725) does it call `_meta.get_field(item)`. If class-level `hasattr()` returns false, control goes directly to the E108 construction at lines 738–748; `_meta.get_field()` is never attempted. Thus a descriptor that raises `AttributeError` on class access makes a valid field appear absent.
2. **`django/db/models/options.py`, `Options.get_field()` — correct independent lookup that is skipped.** Lines 560–583 resolve a field from Django’s metadata map and raise `FieldDoesNotExist` only when no such field exists. This is the lookup the admin check should attempt regardless of `hasattr(model, item)`.
3. **`django/db/models/fields/__init__.py`, `Field.contribute_to_class()` — metadata registration evidence.** Lines 733–741 set field metadata and add the field to `_meta` before installing a class descriptor. A descriptor’s inability to provide a class-level value therefore does not imply that the field is absent from metadata.

For the reported `PositionField`, its class access raises `AttributeError`, so `hasattr(obj.model, 'order')` is false. The current branch consequently emits E108 even though `_meta.get_field('order')` can identify the registered field. The intended validation is to query `_meta.get_field()` independently, falling back to attribute lookup where appropriate, and report E108 only if both fail; then reject a found `ManyToManyField` with E109. The existing ordinary-field coverage in `tests/modeladmin/test_checks.py` (lines 479–510) does not exercise a field descriptor that is only accessible on instances.


## with-tree, repetition 1

Status: Submitted


Diagnosis

1. **Primary suspect — `django/contrib/admin/checks.py`, `BaseModelAdminChecks._check_list_display_item()` (lines 718–749).** The function first excludes callables and `ModelAdmin` attributes (719–722), then only asks model metadata for the field inside `elif hasattr(obj.model, item)` (723–737). If class-level lookup via `hasattr()` returns false, execution goes straight to the E108 construction (738–748); it never tries `_meta.get_field(item)`. For a valid field whose descriptor raises `AttributeError` when accessed on the model class, `hasattr()` is false even though the field exists. The checker therefore mistakes an un-readable class attribute for a missing field and emits a false E108. `Options.get_field()` retrieves registered fields from metadata independently of descriptor access (`django/db/models/options.py:560–583`), so it is the appropriate fallback here.

2. **Secondary suspect — the list-display check tests, `tests/modeladmin/test_checks.py`, `ListDisplayTests` (lines 467–510).** Existing coverage checks a genuinely missing name (479–489), rejects a ManyToMany field (491–499), and accepts ordinary fields/callables (501–510), but does not cover a registered field whose descriptor makes `hasattr(model, name)` false. That gap allowed the regression in the first-ranked function to go undetected.

**Cause and impact:** the validation logic uses `hasattr(model, item)` as a gate to field lookup, conflating “class attribute access failed” with “no model field exists.” In the reported PositionField case, the descriptor’s class-level access fails, so a valid `order` field is rejected at startup; this is a checker false positive, not evidence that the field cannot be displayed on model instances. The check should attempt `_meta.get_field(item)` even when `hasattr()` is false, and only report E108 if both metadata lookup and the applicable attribute lookup fail. If a field is found, retain the ManyToManyField check (E109).


## with-tree, repetition 2

Status: Submitted


Diagnosis: the false admin.E108 is caused by an overly restrictive guard in `ModelAdminChecks._check_list_display_item`, not by the `PositionField` being an invalid list-display value. The startup check treats a field as nonexistent when class-level attribute lookup fails, even though Django’s model metadata can resolve it.

Ranked suspects
1. **`django/contrib/admin/checks.py`, `ModelAdminChecks._check_list_display_item` — primary cause.** At lines 718–722, callable/admin attributes are accepted. Lines 723–738 then gate field lookup on `hasattr(obj.model, item)`: `_meta.get_field(item)` at 725 is reached only if that test succeeds. If it fails, lines 738–748 immediately construct admin.E108. Per the report, the custom field’s descriptor raises `AttributeError` on class access, so `hasattr(model, 'order')` is false despite `order` being a real model field. The validator therefore skips metadata lookup and emits E108. This same branch can also skip the ManyToManyField check at lines 729–735.
2. **`django/db/models/options.py`, `Options.get_field` — relevant lookup that the check bypasses.** Lines 560–583 show that `_meta.get_field()` resolves fields from the forward-fields map / field map and raises `FieldDoesNotExist` only when the name is absent. It is the appropriate source of truth for whether `order` is a model field; it does not depend on successful descriptor access.
3. **The custom field descriptor (external `django-positions` code, not present in this repository) — trigger, not the Django bug.** The reported `AttributeError` during class-level lookup explains why `hasattr()` returns false. Django’s regular `DeferredAttribute` illustrates the distinction: `django/db/models/query_utils.py:122–128` handles `instance is None` by returning the descriptor. The reported custom descriptor apparently does not.

In short, E108 conflates “class attribute lookup raised `AttributeError`” with “no such model field.” The check should attempt `_meta.get_field(item)` independently of `hasattr(obj.model, item)` and only report E108 if both field lookup and the permitted fallback attribute lookup fail; any resolved field should still be checked for ManyToManyField (E109). This is consistent with the behavior described in the issue and preserves detection of genuinely unknown names.


## with-tree, repetition 3

Status: Submitted

Diagnosis

The regression is in Django’s admin list-display validation, not in the PositionField itself. `_check_list_display_item()` rejects a name before consulting model metadata when `hasattr(obj.model, item)` is false. For an instance-only descriptor such as the reported PositionField, class-level attribute access can raise an exception, making `hasattr()` false even though `_meta.get_field(item)` knows the field exists. The validator consequently returns admin.E108 for a valid field.

Ranked suspects (most to least likely):
1. `django/contrib/admin/checks.py`, `BaseModelAdminChecks._check_list_display_item()` — lines 718–749. The early gate is at lines 723–738; the `else` immediately returns E108 at lines 738–748. Since `_meta.get_field()` (lines 725–726) is reached only inside the `hasattr()`-true branch, a failed class `hasattr()` suppresses valid field lookup altogether. This is the direct root cause.
2. `django/contrib/admin/checks.py`, `_check_list_display()` — lines 706–716. It calls the item checker for each configured list_display entry, so it propagates the false E108 into startup checks; it is not independently faulty.
3. `django/contrib/admin/utils.py`, `lookup_field()` — lines 259–282. Runtime resolution tries `_get_non_gfk_field()` / model metadata first (lines 261–263), then obtains the value from the instance (lines 273–281). This supports why an instance-accessible field can work in the changelist even though the check’s class-level `hasattr()` rejects it.

The correct validation flow is to attempt `_meta.get_field(item)` regardless of the result of `hasattr(model, item)`, and report E108 only if both metadata lookup and attribute lookup fail. Once either path yields a field, still reject a ManyToManyField with E109. The current early return explains the precise symptom: known field name `order` gets E108, while genuinely unknown names also get E108 as expected. The affected scope is fields whose descriptors cannot be accessed on the model class but are valid on model instances.

