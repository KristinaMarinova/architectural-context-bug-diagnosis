# Manual review: django__django-13401

Read the issue, pre-fix code and reference patch before scoring. Do not read other reviewers or judge assessments.

Snapshot and issue: see the saved diagnosis logs under `runs/django__django-13401/diagnoses/`. The reference issue and patch below come from the pinned benchmark; source links point to the pre-fix commit.

## Reference evidence

Repository: `django/django`; pre-fix commit: `453967477e3ddae704cd739eac2449c0e13d464c`.

### Original issue

Abstract model field should not be equal across models
Description
	
Consider the following models:
class A(models.Model):
	class Meta:
		abstract = True
	myfield = IntegerField()
class B(A):
	pass
class C(A):
	pass
If I pull the fields of B and C into a shared set, one will be de-duplicated away, because they compare as equal. I found this surprising, though in practice using a list was sufficient for my need. The root of the issue is that they compare equal, as fields only consider self.creation_counter when comparing for equality.
len({B._meta.get_field('myfield'), C._meta.get_field('myfield')}) == 1
B._meta.get_field('myfield') == C._meta.get_field('myfield')
We should adjust __eq__ so that if the field.model is different, they will compare unequal. Similarly, it is probably wise to adjust __hash__ and __lt__ to match.
When adjusting __lt__, it may be wise to order first by self.creation_counter so that cases not affected by this equality collision won't be re-ordered. In my experimental branch, there was one test that broke if I ordered them by model first.
I brought this up on IRC django-dev to check my intuitions, and those conversing with me there seemed to agree that the current behavior is not intuitive.


### Developer reference patch

```diff
diff --git a/django/db/models/fields/__init__.py b/django/db/models/fields/__init__.py
--- a/django/db/models/fields/__init__.py
+++ b/django/db/models/fields/__init__.py
@@ -516,17 +516,37 @@ def clone(self):
     def __eq__(self, other):
         # Needed for @total_ordering
         if isinstance(other, Field):
-            return self.creation_counter == other.creation_counter
+            return (
+                self.creation_counter == other.creation_counter and
+                getattr(self, 'model', None) == getattr(other, 'model', None)
+            )
         return NotImplemented
 
     def __lt__(self, other):
         # This is needed because bisect does not take a comparison function.
+        # Order by creation_counter first for backward compatibility.
         if isinstance(other, Field):
-            return self.creation_counter < other.creation_counter
+            if (
+                self.creation_counter != other.creation_counter or
+                not hasattr(self, 'model') and not hasattr(other, 'model')
+            ):
+                return self.creation_counter < other.creation_counter
+            elif hasattr(self, 'model') != hasattr(other, 'model'):
+                return not hasattr(self, 'model')  # Order no-model fields first
+            else:
+                # creation_counter's are equal, compare only models.
+                return (
+                    (self.model._meta.app_label, self.model._meta.model_name) <
+                    (other.model._meta.app_label, other.model._meta.model_name)
+                )
         return NotImplemented
 
     def __hash__(self):
-        return hash(self.creation_counter)
+        return hash((
+            self.creation_counter,
+            self.model._meta.app_label if hasattr(self, 'model') else None,
+            self.model._meta.model_name if hasattr(self, 'model') else None,
+        ))
 
     def __deepcopy__(self, memodict):
         # We don't have to deepcopy very much here, since most things are not

```

### Pre-fix source files

Open these exact pre-fix files to verify the diagnosis. A changed file is evidence, not automatically the sole faulty location.

- [django/db/models/fields/__init__.py](https://github.com/django/django/blob/453967477e3ddae704cd739eac2449c0e13d464c/django/db/models/fields/__init__.py) — also available in the local snapshot.

## baseline, repetition 1

Status: Submitted

Diagnosis: abstract-base fields are deep-copied into each concrete subclass, but the copied fields retain the same `creation_counter`. Since `Field` identity comparisons currently use only that counter, the two distinct bound fields compare equal and have the same hash, so a set collapses them.

Ranked suspects:
1. `django/db/models/fields/__init__.py`, `Field.__eq__`, `Field.__hash__`, and `Field.__lt__` (lines 516–529): direct cause. Equality (519) and hashing (529) use only `creation_counter`; ordering (525) does too.
2. `django/db/models/base.py`, abstract-field inheritance (lines 272–278): each child gets a `copy.deepcopy(field)` and attaches that copy. `Field.__deepcopy__` uses `copy.copy(self)` (lines 531–539), retaining the counter value.
3. `django/db/models/fields/__init__.py`, `Field.contribute_to_class` (lines 755–764): when each copy is attached, its `model` is set to the respective child, confirming these are fields for different models despite the shared counter.
4. `django/db/models/options.py`, `Options.add_field` (lines 260–270): fields are inserted with `bisect.insort`, so changing `__lt__` affects ordering too. Keep creation order as the primary ordering key to avoid reordering fields whose counters differ; include model identity only to distinguish equal-counter fields.

Thus `B` and `C`’s inherited fields have equal counters but different `model` values. Include the model in equality and hashing (consistently), and in the tie-break for ordering; the collision originates in the Field comparison methods, not in set behavior.


## baseline, repetition 2

Status: Submitted

Diagnosis: the equality collision is caused by Field's comparison methods, not by the set or model lookup.

1. **`django/db/models/fields/__init__.py`, `Field.__eq__`, `Field.__hash__`, and `Field.__lt__` (lines 516–529)** — `__eq__` compares only `creation_counter` (519), and `__hash__` hashes only that counter (529); neither uses `model`. `__lt__` also orders solely by the counter (525). Therefore two fields with the same counter compare equal and hash identically, so a set retains only one of them.
2. **`django/db/models/base.py`, `ModelBase` abstract-field inheritance (lines 272–279)** — each concrete child receives a deep copy of the abstract base's field (277), then contributes that copy to the child class (278). Deep copying preserves the field's `creation_counter`, so B's and C's copies have the same counter even though they are distinct model fields.
3. **`django/db/models/fields/__init__.py`, `Field.contribute_to_class` (lines 755–764)** — contribution assigns each copied field its owning class as `self.model` (763). Thus the fields carry different model identities, but the current equality/hash implementation ignores that distinguishing attribute.

The reported `len({B...myfield, C...myfield}) == 1` follows directly from (1) and (2). Including `model` in equality and hashing would make fields on different models distinct; ordering should also be updated consistently. `Options.add_field()` uses `bisect.insort()` and relies on field ordering ( `django/db/models/options.py`, lines 260–270), so changing `__lt__` should preserve creation-counter ordering as the report suggests.


## baseline, repetition 3

Status: Submitted


Diagnosis: fields inherited from an abstract model are deep-copied for each concrete child, retaining the original field’s creation_counter. Each copy is later attached to its own model, but comparison ignores that distinction. Consequently, B.myfield and C.myfield have the same counter, compare equal, and have identical hashes, so a set removes one; ordering also cannot distinguish them.

Ranked suspect files/functions:
1. `django/db/models/fields/__init__.py` — primary defect: `Field.__eq__` (516–520) tests only creation_counter, while `Field.__hash__` (528–529) hashes only that counter. `Field.__lt__` (522–526) likewise orders only by counter and should be considered consistently.
2. `django/db/models/base.py` — abstract inheritance trigger: the abstract-base model path deep-copies fields for each child at lines 272–278, preserving the creation_counter.
3. `django/db/models/fields/__init__.py` and `django/db/models/options.py` — confirming context: `Field.contribute_to_class` assigns the owning class to `self.model` (755–764), and `Options.add_field` uses ordering to insert fields (options.py 260–270). The copies therefore have different models; the comparison methods simply omit that identity.

A consistent remedy should include model identity in equality and hashing and align ordering, while retaining creation_counter as the first ordering key so unrelated field ordering is not needlessly changed.


## with-tree, repetition 1

Status: Submitted

Diagnosis

The defect is in Field's comparison methods: the equality key omits the owning model. Abstract-field inheritance deep-copies the same field into each concrete child, preserving its creation_counter, so the copies on B and C have equal counters. Once attached, each copy has a distinct .model, but Field.__eq__ compares only creation_counter; the fields therefore compare equal and a set collapses them. Field.__hash__ also hashes only that counter, matching the faulty equality and enabling the reported de-duplication.

Ranked suspects
1. django/db/models/fields/__init__.py — Field.__eq__ (lines 516–520), Field.__hash__ (528–529), and Field.__lt__ (522–526). These are the root cause and the coordinated fix surface. Equality should distinguish fields whose model differs; hash must use the same equality identity. Ordering should retain creation_counter as its primary key, then distinguish models for tied counters, so existing ordering between different counters is not needlessly reordered.
2. django/db/models/base.py — ModelBase abstract-field inheritance (272–278), with private-field copying at 289–306. This is the path producing separate field objects for child models; it is behaving as designed, not the faulty comparison.
3. django/db/models/fields/__init__.py — Field.contribute_to_class (755–764). This assigns each copied field its owning model, supplying the identity the comparison logic currently ignores.

Evidence/causal chain: `copy.deepcopy(field)` in `base.py:277` clones the abstract base field, and `add_to_class()` contributes the clone to each child; `contribute_to_class()` writes `self.model = cls` at `fields/__init__.py:763`. The original field counter is set at `fields/__init__.py:161–167` and deepcopy preserves it. Yet equality at lines 516–520 checks only that counter, while hash at 528–529 does likewise. Thus B and C's copies have the same counter but different model owners and still compare/hash as the same field. No separate set or model-inheritance implementation bug is indicated.


## with-tree, repetition 2

Status: Submitted


Diagnosis (ranked suspects)

1. `django/db/models/fields/__init__.py` — `Field.__eq__`, `Field.__hash__`, and `Field.__lt__` (lines 516–529). This is the direct defect: equality and hashing use only `creation_counter` (lines 518–519 and 528), and ordering also compares only that counter (lines 522–525). Thus fields with the same counter compare equal and hash alike, regardless of the model to which each field belongs. A set therefore treats them as one element.

2. `django/db/models/base.py` — abstract-field inheritance in `ModelBase` (lines 272–279). Each concrete child inheriting an abstract model's field gets a `copy.deepcopy(field)` (line 277), so the copies retain the original field's creation counter. They are then attached separately to the child models. `Field.contribute_to_class()` sets each attached field's `model` to that class (`django/db/models/fields/__init__.py:757–764`). Consequently B and C's fields have different models but identical creation counters—the exact collision exposed by the report.

3. `django/db/models/options.py` — `Options.add_field()` (lines 260–270). It uses `bisect.insort()` to order local fields, relying on `Field.__lt__`. If comparison is changed, ordering must remain compatible with equality and preserve creation-counter ordering; the report specifically warns that ordering by model first can reorder existing cases. This is a related consistency concern, not the source of set de-duplication.

Root cause: abstract inheritance correctly creates a distinct field instance for each child, but the field comparison contract ignores `field.model`. Include model identity in equality and hashing so fields owned by distinct models remain distinct; update ordering consistently, keeping `creation_counter` first to avoid unnecessary reordering. The reported `B._meta.get_field('myfield') == C._meta.get_field('myfield')` and set length of 1 follow directly from these implementations.


## with-tree, repetition 3

Status: Submitted


Diagnosis (ranked suspects)

1. `django/db/models/fields/__init__.py` — `Field.__eq__` (lines 516–520), `Field.__hash__` (528–529), and `Field.__lt__` (522–526). This is the direct bug. Equality and hashing use only `creation_counter`, so fields with the same counter compare equal and have identical hashes even when attached to different models. `__lt__` also uses only that counter, so it cannot order such distinct fields. `@total_ordering` at line 84 derives the remaining ordering operations from these methods.

2. `django/db/models/base.py` — `ModelBase.__new__` abstract-base inheritance (272–279). For each concrete subclass, Django `deepcopy()`s the abstract parent’s field and adds that copy to the subclass. Deepcopy preserves the field’s `creation_counter`, so sibling models receive distinct field objects carrying the same counter. `Field.contribute_to_class()` in `django/db/models/fields/__init__.py` (755–764) sets each copy’s `model` to its concrete class, establishing the model distinction that the comparison methods currently ignore.

3. `django/db/models/options.py` — `Options.add_field()` (260–271). It inserts fields with `bisect.insort()` and relies on field ordering. Any ordering fix should retain `creation_counter` as the first ordering criterion, as the report suggests, so the established declaration order remains intact; use a model-based tie-break only when counters collide.

Cause and impact: abstract inheritance copies a field without assigning it a new creation counter. Since `Field.__eq__` and `__hash__` consider only that preserved counter, `B`’s and `C`’s `myfield` compare equal and collapse in a set. Fix equality and hashing consistently to account for the owning model as well as the counter, and update ordering consistently to distinguish the collision while preserving counter-first ordering.

