# Top-1 localization audit of positive matches

AI-assisted review of saved predictions. No new inference or changes to scores. This checks extraction and patch overlap only. It is separate from the independent human assessments of diagnosis correctness and clarity.

The review covered all 271 file hits, including all 228 function hits. The original first suspects were checked against the extracted predictions. A separate pass using Python AST on pre-fix sources and old-side patch context reproduced the reference functions for 58 files across 94 hunks in 50 cases. No false positives were identified under the specified Top-1 rules. A match to any changed target counts even for multi-target fixes.

| Condition | File hits | Also function hits | Function misses among file hits | Function unavailable among file hits |
|---|---:|---:|---:|---:|
| Baseline | 134 | 111 | 12 | 11 |
| With map | 137 | 117 | 10 | 10 |

## Special checks

- Django 13406. All five function hits explicitly identify the setter (212–213), which is patched. The getter shares its name.
- Django 13410. All six function hits identify the POSIX implementation of lock at 109–111 by line or branch. There are three definitions of lock in this file.
- Django 11740 W3 and 12143 W2. The abbreviated method names each resolve uniquely.
- Astropy 12907 B3. The shared ranking heading supplies the file for the first suspect.
- Astropy 7336 and Sphinx 7462. Positive nested-function predictions explicitly name the inner definition.

## Evidence by run

B denotes baseline and W denotes with-tree. Each heading gives the patch targets. Rows show original diagnosis excerpts with Markdown formatting simplified. The function column indicates whether the file hit also matched a function. N/A means no pre-fix function was identified for the case.

## astropy__astropy-12907

- astropy/modeling/separable.py — _cstack

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | astropy/modeling/separable.py, _cstack, lines 241–247 — root cause. When right is a Model, lines 241–242 compute its coordinate matrix. When it is an ndarray (as _separable returns for a nested compound), lines… |
| B2 | Yes | astropy/modeling/separable.py, _cstack — root cause (lines 219–247). When an operand is a model, _cstack obtains its dependency matrix with _coord_matrix (lines 236–242). When the right operand is already an nd… |
| B3 | Yes | [Shared heading: astropy/modeling/separable.py] _cstack — primary cause, lines 241–246. When right is an ndarray (as it is when the right child is itself a compound model), lines 242–245 allocate cright and pla… |
| W1 | Yes | astropy/modeling/separable.py, _cstack (primary cause), lines 219–247. For a right operand that is already a matrix, lines 243–245 allocate a destination matrix and fill its lower-right block with 1s, rather th… |
| W2 | Yes | astropy/modeling/separable.py, _cstack (lines 219–247) — direct cause. When the left or right child is already a matrix, the left-child branch (239–240) copies that matrix into its output block. But the right-c… |
| W3 | Yes | astropy/modeling/separable.py — _cstack, lines 219–247 (root cause; specifically 242–245). It substitutes ones for a computed right-child separability matrix rather than embedding that matrix. 2. astropy/modeli… |

## astropy__astropy-13453

- astropy/io/ascii/html.py — HTML.write

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary cause — astropy/io/ascii/html.py, HTML.write() (lines 342–356, 426–453). The override initializes self.data.header.cols and sets fill values, but never invokes self.data._set_col_formats() or self.data.… |
| B2 | Yes | Primary cause — astropy/io/ascii/html.py, HTML.write() (especially lines 426–441). The HTML writer builds cell values itself by calling col.info.iter_str_vals() directly (lines 433–441; for ordinary columns lin… |
| B3 | Yes | astropy/io/ascii/html.py, HTML.write() — primary cause. The HTML writer overrides the usual writer path (starts at lines 342–356), and its per-column value iterators at lines 426–441 call col.info.iter_str_vals… |
| W1 | Yes | Primary suspect — astropy/io/ascii/html.py, HTML.write() (lines 342–356, 426–441). The HTML writer has a custom write path. It sets fill values, but when producing table cells it calls col.info.iter_str_vals() … |
| W2 | Yes | astropy/io/ascii/html.py, HTML.write() — primary cause. The writer starts at lines 342–356, sets up columns/fill values, and then formats cells using col.info.iter_str_vals() directly: for ordinary columns at l… |
| W3 | Yes | astropy/io/ascii/html.py, HTML.write() — primary cause. It takes the table columns directly at lines 349–351, then builds cell-value iterators with col.info.iter_str_vals() at lines 433–440. This method never c… |

## astropy__astropy-14539

- astropy/io/fits/diff.py — TableDataDiff._diff

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary suspect — astropy/io/fits/diff.py, TableDataDiff._diff (lines 1445–1463; especially 1452–1463). The comparator has a special per-row np.allclose path only when "P" in col.format (1452–1461). A QD column… |
| B2 | Yes | astropy/io/fits/diff.py, TableDataDiff._diff — primary cause. At lines 1445–1463 it gets the two column arrays, handles floating columns specially, then selects elementwise np.allclose only when "P" in col.form… |
| B3 | Yes | astropy/io/fits/diff.py, TableDataDiff._diff — primary cause (lines 1445–1464, especially 1452–1464). The table diff has a dedicated per-row np.allclose path only when "P" in col.format (1452–1462). A QD column… |
| W1 | Yes | ## Diagnosis Primary suspect — astropy/io/fits/diff.py, TableDataDiff._diff (lines 1445–1463). This is the direct cause. The code handles floating arrays first, then selects the variable-length-array comparison… |
| W2 | Yes | astropy/io/fits/diff.py, TableDataDiff._diff — root cause. At lines 1445–1463, table columns are loaded and compared; the row-wise VLA comparison is selected only by elif "P" in col.format (1452–1461). The repo… |
| W3 | Yes | astropy/io/fits/diff.py — TableDataDiff._diff, lines 1445–1463 (root cause). The comparison special-cases floating arrays at 1448–1451, then sends columns whose format contains P through per-row np.allclose at … |

## astropy__astropy-14598

- astropy/io/fits/card.py — Card._split

| Run | Function hit | First suspect excerpt |
|---|---|---|
| W2 | No | astropy/io/fits/card.py — Card._format_long_image() (lines 1044–1076), together with Card._split() (lines 840–875): primary cause. For a long value, _format_long_image() escapes apostrophes by replacing each ' … |

## astropy__astropy-7166

- astropy/utils/misc.py — InheritDocstrings.__init__

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | astropy/utils/misc.py, InheritDocstrings.__init__ (lines 530–538; especially 531–533): this is the root cause. The metaclass only processes members for which inspect.isfunction(val) is true. A property declared… |
| B2 | Yes | astropy/utils/misc.py — InheritDocstrings.__init__ (primary cause), lines 523–540. The inheritance loop only runs when inspect.isfunction(val) is true (lines 530–533). A property stored in a class namespace is … |
| B3 | Yes | astropy/utils/misc.py, InheritDocstrings.__init__ — primary suspect (lines 523–540). At lines 530–533, the class-body scan only accepts members for which inspect.isfunction(val) is true. A property declaration … |
| W1 | Yes | astropy/utils/misc.py, InheritDocstrings.__init__ — root cause (lines 523–540). The class-body loop examines each member at lines 530–533, but its only eligibility check is inspect.isfunction(val) (line 531). A… |
| W2 | Yes | astropy/utils/misc.py, InheritDocstrings.__init__ (lines 523–540; especially 530–537) — primary cause. The loop only processes an attribute when inspect.isfunction(val) is true (line 531). A property in the cla… |
| W3 | Yes | astropy/utils/misc.py, InheritDocstrings.__init__ — root cause. At lines 530–533, the loop only processes class-body members when inspect.isfunction(val) is true, the name is public, and its docstring is missin… |

## astropy__astropy-7336

- astropy/units/decorators.py — QuantityInput.__call__.wrapper

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary cause — astropy/units/decorators.py, QuantityInput.__call__ / its wrapper (especially lines 220–226). The wrapper invokes the decorated function at lines 220–222, then treats every annotation other than… |
| B2 | No | Primary suspect — astropy/units/decorators.py, QuantityInput.__call__ (lines 220–226). The wrapper calls the decorated function and stores its result in return_ (line 222). It then treats every present return a… |
| B3 | No | astropy/units/decorators.py, QuantityInput.__call__ (root cause), lines 220–226. Line 222 obtains the original function's return value; lines 223–224 test only whether the annotation is present and then call re… |
| W1 | Yes | astropy/units/decorators.py — QuantityInput.__call__ / inner wrapper (root cause), lines 155–228, especially 220–226. The wrapper calls the decorated function at line 222, then converts every non-empty return a… |
| W2 | Yes | astropy/units/decorators.py, QuantityInput.__call__’s nested wrapper — root cause. At lines 220–224 the wrapper calls the decorated function, then treats every non-empty return annotation as a unit and uncondit… |
| W3 | Yes | astropy/units/decorators.py, QuantityInput.__call__’s inner wrapper — primary cause. At lines 220–226, the wrapper calls the decorated function, then converts its result whenever wrapped_signature.return_annota… |

## django__django-11299

- django/db/models/sql/query.py — Query._add_q

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary cause — django/db/models/sql/query.py, Query._add_q() (lines 1327–1348). Query.build_where() deliberately starts check-expression compilation with simple_col=True (lines 1324–1325). But when _add_q() en… |
| B2 | Yes | Root cause — django/db/models/sql/query.py, Query._add_q() (lines 1324–1348). Query.build_where() explicitly starts constraint compilation with simple_col=True (1324–1325), because check-constraint SQL must use… |
| B3 | Yes | Root cause — django/db/models/sql/query.py, Query._add_q() (lines 1327–1348). Query.build_where() deliberately starts constraint compilation with simple_col=True (line 1325), so check-constraint columns should … |
| W1 | Yes | django/db/models/sql/query.py — Query._add_q() (primary defect), lines 1337–1348. At lines 1339–1341, recursion into a child Node passes positional options but omits simple_col. Contrast this with the leaf path… |
| W2 | Yes | django/db/models/sql/query.py, Query._add_q() (primary cause), lines 1327-1348. The recursive call at 1339-1341 omits simple_col=simple_col, making compilation depend on Q-tree nesting. _get_col() at lines 71-7… |
| W3 | Yes | django/db/models/sql/query.py, Query._add_q() (primary root cause), lines 1324–1348. build_where() starts building a constraint with simple_col=True (lines 1324–1325), but when _add_q() encounters a nested Q no… |

## django__django-11433

- django/forms/models.py — construct_instance

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/forms/models.py — construct_instance() (lines 41–59; direct cause). The function first confirms the model field exists in form.cleaned_data (lines 41–44), but then independently skips assigning it if it … |
| B2 | Yes | django/forms/models.py — construct_instance() (primary cause), lines 31–64; especially 39–53. It iterates model fields and, once a field is present in form.cleaned_data (line 43), checks whether the model field… |
| B3 | Yes | Primary suspect — django/forms/models.py, construct_instance() (lines 39–53). It iterates model fields represented in cleaned_data (lines 41–43), but then unconditionally preserves a model default whenever valu… |
| W1 | Yes | django/forms/models.py, construct_instance() — root cause. At lines 39–43, it checks that a model field has a cleaned_data value, but lines 49–53 then skip assigning that value whenever the model field has a de… |
| W2 | Yes | django/forms/models.py, construct_instance() (lines 31–64) — primary cause. The function takes values from form.cleaned_data (line 39), and fields with a cleaned value pass the initial eligibility checks (lines… |
| W3 | Yes | django/forms/models.py — construct_instance() (primary suspect), lines 39–53 and 59. The function correctly finds model fields present in form.cleaned_data (lines 41–43), but then unconditionally skips assignme… |

## django__django-11551

- django/contrib/admin/checks.py — ModelAdminChecks._check_list_display_item

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | No | Primary cause — django/contrib/admin/checks.py, CheckRegistry._check_list_display_item() (lines 718–749). The check first tests hasattr(obj.model, item) at line 723. Only if that is true does it call obj.model.… |
| B2 | Yes | django/contrib/admin/checks.py, ModelAdminChecks._check_list_display_item() (lines 718–749) — root cause. The checker first checks whether item is callable or an attribute of the ModelAdmin (lines 719–722). It … |
| B3 | Yes | django/contrib/admin/checks.py, ModelAdminChecks._check_list_display_item() — direct cause. At lines 718–723 it accepts admin attributes, then gates model-field validation on hasattr(obj.model, item). Only insi… |
| W1 | No | Primary suspect — django/contrib/admin/checks.py, BaseModelAdminChecks._check_list_display_item() (lines 718–749). The function first excludes callables and ModelAdmin attributes (719–722), then only asks model… |
| W2 | Yes | django/contrib/admin/checks.py, ModelAdminChecks._check_list_display_item — primary cause. At lines 718–722, callable/admin attributes are accepted. Lines 723–738 then gate field lookup on hasattr(obj.model, it… |
| W3 | No | django/contrib/admin/checks.py, BaseModelAdminChecks._check_list_display_item() — lines 718–749. The early gate is at lines 723–738; the else immediately returns E108 at lines 738–748. Since _meta.get_field() (… |

## django__django-11740

- django/db/migrations/autodetector.py — MigrationAutodetector.generate_altered_fields

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B2 | Yes | Primary cause — django/db/migrations/autodetector.py, MigrationAutodetector.generate_altered_fields() (lines 904–978). The UUIDField-to-ForeignKey edit keeps the same field name and remains a concrete, non-M2M … |
| B3 | Yes | django/db/migrations/autodetector.py, MigrationAutodetector.generate_altered_fields() — root cause (lines 904–974). It detects the field change and adds operations.AlterField(...) at lines 966–974 without passi… |
| W1 | Yes | django/db/migrations/autodetector.py, MigrationAutodetector.generate_altered_fields() (lines 904–979), especially 966–974 — root cause. When a field changes from UUIDField to ForeignKey, it is still a concrete,… |
| W2 | Yes | Primary suspect — django/db/migrations/autodetector.py, MigrationAutodetector.generate_altered_fields() (lines 904–978; especially 966–974). The reported edit keeps the field name and changes its type, so it is… |
| W3 | Yes | django/db/migrations/autodetector.py — generate_altered_fields() (lines 904–978), primary cause. At lines 966–974 it creates operations.AlterField(...) without passing dependencies. In contrast, _generate_added… |

## django__django-12143

- django/contrib/admin/options.py — ModelAdmin._get_edited_object_pks

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/contrib/admin/options.py, ModelAdmin._get_edited_object_pks() — root cause (lines 1632–1635). At line 1634, prefix is interpolated directly into a regular expression: r'{}-\d+-{}$'.format(prefix, ...). A… |
| B2 | Yes | django/contrib/admin/options.py, ModelAdmin._get_edited_object_pks() — primary cause (lines 1632–1635). Line 1634 interpolates the caller-supplied formset prefix directly into a regular expression: r'{}-\d+-{}$… |
| W1 | Yes | django/contrib/admin/options.py, ModelAdmin._get_edited_object_pks() — primary cause ([lines 1632–1635](django/contrib/admin/options.py#L1632-L1635)). It interpolates prefix directly into a regular expression: … |
| W2 | Yes | django/contrib/admin/options.py::_get_edited_object_pks() — direct cause, lines 1632–1635. It can fail to recognize the posted PK keys, recognize unintended keys, or raise while compiling the pattern. 2. django… |
| W3 | Yes | django/contrib/admin/options.py, ModelAdmin._get_edited_object_pks() — root cause (line 1634). The method builds r'{}-\d+-{}$' by formatting prefix directly into a regex. Because the prefix is regex syntax rath… |

## django__django-12308

- django/contrib/admin/utils.py — display_for_field

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/contrib/admin/utils.py, display_for_field() (lines 380–402) — primary cause. JSONField has no dedicated branch, so non-null values fall through at line 402 to display_for_value(). That function’s generic… |
| B2 | Yes | Primary suspect — django/contrib/admin/utils.py, display_for_field() (lines 380–402), especially line 402. The function has special formatting for several field types, but no JSONField case. Non-null JSON value… |
| B3 | Yes | django/contrib/admin/utils.py, display_for_field() (lines 380-402) — primary defect and appropriate fix location. Add handling for models.JSONField before the generic fallback, formatting with the corresponding… |
| W1 | Yes | django/contrib/admin/utils.py, display_for_field() (lines 380–402; especially 402): this function handles known scalar types, then sends all other fields to display_for_value(). JSONField has no special case, s… |
| W2 | Yes | django/contrib/admin/utils.py, display_for_field() — primary cause (lines 380–402). Readonly model fields reach this shared formatter. It handles several specific field types, then falls through at line 402 to … |
| W3 | Yes | django/contrib/admin/utils.py, display_for_field() (lines 380–402) — primary cause. It handles several field types specially, but has no JSONField branch; JSON values therefore fall through at lines 401–402 to … |

## django__django-12406

- django/db/models/fields/related.py — ForeignKey.formfield
- django/forms/models.py — ModelChoiceField.__init__

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/forms/models.py — ModelChoiceField.__init__ (lines 1184–1191) is the primary cause. empty_label defaults to "---------"; it is cleared only when the field is required and its initial value is non-None (1… |
| B3 | Yes | django/forms/models.py — ModelChoiceField.__init__() (lines 1184–1197), with ModelChoiceIterator.__iter__() (1148–1151): primary cause. Unless the field is both required and given a non-None initial value, __in… |
| W1 | Yes | django/forms/models.py, ModelChoiceField.__init__ — primary cause (lines 1184–1197). empty_label defaults to "---------"; it is disabled only when required is true and the form field's initial is non-None (1188… |
| W2 | Yes | django/forms/models.py, ModelChoiceField.__init__ (lines 1184–1201) — primary cause. The field only sets empty_label = None when it is required and has a non-None initial value (1188–1191). A new ModelForm has … |

## django__django-13195

- django/contrib/messages/storage/cookie.py — CookieStorage._update_cookie
- django/contrib/sessions/middleware.py — SessionMiddleware.process_response
- django/http/response.py — HttpResponseBase.delete_cookie

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/http/response.py:213–220 — root cause (HttpResponseBase.delete_cookie). It calls set_cookie() to expire the cookie, but doesn't pass samesite (lines 217–220). Since set_cookie() only emits SameSite when … |
| B2 | Yes | django/http/response.py, HttpResponseBase.delete_cookie() (lines 213–220) — root cause. It expires a cookie by calling set_cookie() with only key, max-age, path, domain, secure-for-prefixes, and expires. It sup… |
| B3 | Yes | django/http/response.py — HttpResponseBase.delete_cookie() (root cause), lines 213–220. It calls set_cookie() with only deletion expiry, path/domain, and a secure value derived solely from the __Secure-/__Host-… |
| W1 | Yes | django/http/response.py, HttpResponseBase.delete_cookie() (lines 213-220) — primary root cause. Its API/call to set_cookie() drops SameSite when creating the deletion cookie. 2. django/contrib/messages/storage/… |
| W2 | Yes | django/http/response.py — HttpResponseBase.delete_cookie(), lines 213–220 (primary). The method accepts only key, path, and domain; its set_cookie() call at lines 217–220 supplies expiry and the prefix-derived … |
| W3 | Yes | Root cause — django/http/response.py, HttpResponseBase.delete_cookie() (lines 213–220). It calls set_cookie() with expiry, path, domain, and a secure value only for __Secure-/__Host- names, but supplies no same… |

## django__django-13401

- django/db/models/fields/__init__.py — Field.__eq__, Field.__hash__, Field.__lt__

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/db/models/fields/__init__.py, Field.__eq__, Field.__hash__, and Field.__lt__ (lines 516–529): direct cause. Equality (519) and hashing (529) use only creation_counter; ordering (525) does too. 2. django/… |
| B2 | Yes | django/db/models/fields/__init__.py, Field.__eq__, Field.__hash__, and Field.__lt__ (lines 516–529) — __eq__ compares only creation_counter (519), and __hash__ hashes only that counter (529); neither uses model… |
| B3 | Yes | django/db/models/fields/__init__.py — primary defect: Field.__eq__ (516–520) tests only creation_counter, while Field.__hash__ (528–529) hashes only that counter. Field.__lt__ (522–526) likewise orders only by … |
| W1 | Yes | django/db/models/fields/__init__.py — Field.__eq__ (lines 516–520), Field.__hash__ (528–529), and Field.__lt__ (522–526). These are the root cause and the coordinated fix surface. Equality should distinguish fi… |
| W2 | Yes | django/db/models/fields/__init__.py — Field.__eq__, Field.__hash__, and Field.__lt__ (lines 516–529). This is the direct defect: equality and hashing use only creation_counter (lines 518–519 and 528), and order… |
| W3 | Yes | django/db/models/fields/__init__.py — Field.__eq__ (lines 516–520), Field.__hash__ (528–529), and Field.__lt__ (522–526). This is the direct bug. Equality and hashing use only creation_counter, so fields with t… |

## django__django-13406

- django/db/models/query.py — QuerySet.query

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/db/models/query.py — QuerySet.query setter (lines 211–213): primary cause. Assigning a restored query only replaces self._query; it does not update the receiving queryset’s result iterable. In the reprod… |
| B2 | No | django/db/models/query.py, QuerySet.__init__() and the query setter (lines 187–213) — primary cause. A fresh queryset initializes _iterable_class to ModelIterable and _fields to None (lines 197–199). Assigning … |
| B3 | Yes | Root cause — django/db/models/query.py, QuerySet.query setter (lines 203–214, especially 211–214). The documented restore operation assigns an unpickled SQL Query to an ordinary queryset. The setter only replac… |
| W1 | Yes | django/db/models/query.py — QuerySet.query setter (lines 203–214), primary cause. The setter only assigns self._query = value (lines 211–214); it does not update the result iterable. A fresh QuerySet, such as T… |
| W2 | Yes | django/db/models/query.py — QuerySet.query setter (lines 203–213), highest-confidence cause. A newly constructed queryset initializes _iterable_class to ModelIterable at line 198. Assigning the unpickled query … |
| W3 | Yes | django/db/models/query.py, QuerySet.query setter (lines 203–214; especially 211–214) — primary suspect. The setter only assigns self._query = value; it does not update the queryset’s result iterable or field me… |

## django__django-13410

- django/core/files/locks.py — lock, unlock

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/core/files/locks.py — lock() (lines 109–111) and unlock() (lines 113–115): primary cause; the return-value comparison assumes a C-style zero success return and neither function converts OSError to False.… |
| B2 | Yes | django/core/files/locks.py — POSIX lock() at lines 109–111 is the primary cause. In the fcntl branch, it assigns fcntl.flock(...) to ret and returns ret == 0. CPython’s fcntl.flock() returns None when the opera… |
| B3 | Yes | django/core/files/locks.py — POSIX lock() and unlock() (lines 108–115; specifically 109–115): primary cause. In the fcntl-available branch, both functions assign the result of fcntl.flock() to ret and return re… |
| W1 | Yes | django/core/files/locks.py — POSIX lock() and unlock() implementations, lines 108–115 (primary cause). Each function assigns the result of fcntl.flock() and returns ret == 0 (lines 110–111 and 114–115). On succ… |
| W2 | Yes | django/core/files/locks.py, POSIX lock() — lines 108–111. This is the primary defect. The function stores the result of fcntl.flock() and returns ret == 0. A successful flock() call returns None, so the compari… |
| W3 | Yes | django/core/files/locks.py — POSIX lock() and unlock() (lines 108–115), primary cause. Both assign the result of fcntl.flock() and compare it with 0. On successful CPython fcntl.flock() calls the return value i… |

## django__django-13449

- django/db/models/expressions.py — no function target

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | N/A | django/db/models/expressions.py:18–29 — SQLiteNumericMixin.as_sqlite() (primary cause). On SQLite, this mixin calls the expression’s normal SQL generator and wraps the resulting SQL in CAST(... AS NUMERIC) when… |
| B2 | N/A | django/db/models/expressions.py — SQLiteNumericMixin.as_sqlite() (lines 18–30), inherited by Func (line 633). This is the direct cause. On SQLite it wraps any expression whose output_field is a DecimalField in … |
| B3 | N/A | django/db/models/expressions.py, SQLiteNumericMixin.as_sqlite() (lines 18–30; especially 23–28): this SQLite-specific mixin wraps an expression whose output field is DecimalField in CAST(... AS NUMERIC). Func i… |
| W1 | N/A | django/db/models/expressions.py — SQLiteNumericMixin.as_sqlite() and Window.as_sql() (primary cause). The mixin at lines 18–29 wraps an expression whose output field is DecimalField in CAST(... AS NUMERIC). Fun… |
| W2 | N/A | django/db/models/expressions.py — SQLiteNumericMixin.as_sqlite() / Func (lines 18–30, 633). The mixin calls self.as_sql() and, when output_field is a DecimalField, wraps that SQL in CAST(... AS NUMERIC) (lines … |
| W3 | N/A | django/db/models/expressions.py — SQLiteNumericMixin.as_sqlite() (lines 18–30), inherited by Func (line 633). This is the direct cause: on SQLite, if an expression's output field is a DecimalField, the mixin wr… |

## django__django-13568

- django/contrib/auth/checks.py — check_user_model

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary suspect — django/contrib/auth/checks.py, check_user_model() (lines 54–77). The uniqueness check tests only cls._meta.get_field(cls.USERNAME_FIELD).unique (line 55). A UniqueConstraint(fields=['username'… |
| B2 | Yes | django/contrib/auth/checks.py, check_user_model() — primary cause. Lines 54–55 gate the check solely on not cls._meta.get_field(cls.USERNAME_FIELD).unique; lines 56–65 then emit auth.E003 for the default ModelB… |
| B3 | Yes | django/contrib/auth/checks.py, check_user_model() (lines 54-76) — direct cause. The check only inspects the field flag and never consults model constraints. The error/warning messages are therefore incorrect wh… |
| W1 | Yes | django/contrib/auth/checks.py, check_user_model() — primary cause. Lines 54–55 treat not cls._meta.get_field(cls.USERNAME_FIELD).unique as proof that the username is not unique. The resulting default-backend er… |
| W2 | Yes | django/contrib/auth/checks.py, check_user_model() — primary cause. At lines 54–55 it decides username uniqueness solely with not cls._meta.get_field(cls.USERNAME_FIELD).unique. A UniqueConstraint(fields=['usern… |
| W3 | Yes | django/contrib/auth/checks.py, check_user_model() — primary cause (lines 54–77). Line 55 tests only cls._meta.get_field(cls.USERNAME_FIELD).unique. If false, the code emits E003 for the default backend (lines 5… |

## django__django-13786

- django/db/migrations/operations/models.py — CreateModel.reduce

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Root cause — django/db/migrations/operations/models.py, CreateModel.reduce() (lines 139–147). The reduction does not reproduce the clearing semantics of the operation it absorbs. 2. Semantic reference — same fi… |
| B2 | Yes | Primary suspect — django/db/migrations/operations/models.py, CreateModel.reduce() (lines 139–147). When reducing a same-model AlterModelOptions, it constructs the replacement CreateModel with options={self.opti… |
| B3 | Yes | django/db/migrations/operations/models.py — CreateModel.reduce() (primary cause), lines 139–147. For a same-model AlterModelOptions, it constructs a replacement with options={self.options, operation.options} (l… |
| W1 | Yes | django/db/migrations/operations/models.py, CreateModel.reduce() — lines 139–147 are the defect. The AlterModelOptions branch constructs a replacement CreateModel with options={self.options, operation.options} (… |
| W2 | Yes | Primary cause — django/db/migrations/operations/models.py, CreateModel.reduce() (lines 139–148, especially 144). When the following operation is an AlterModelOptions for the same model, the reducer constructs a… |
| W3 | Yes | django/db/migrations/operations/models.py, CreateModel.reduce() — primary cause. Lines 139–147 match the same-model AlterModelOptions and build the replacement with options={self.options, operation.options} (li… |

## django__django-14053

- django/contrib/staticfiles/storage.py — HashedFilesMixin.post_process

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/contrib/staticfiles/storage.py — HashedFilesMixin.post_process() (lines 203–249), primary cause. It yields every result from an initial pass over all paths (231–232), then replaces paths with the adjusta… |
| B2 | Yes | django/contrib/staticfiles/storage.py — HashedFilesMixin.post_process() (lines 229–243), primary cause. It yields every result from an initial _post_process() pass at line 231, then yields every result from eac… |
| B3 | Yes | Primary cause — django/contrib/staticfiles/storage.py, HashedFilesMixin.post_process() (lines 229–243). It yields every tuple from an initial _post_process() run over all paths (lines 231–232), then yields agai… |
| W1 | Yes | django/contrib/staticfiles/storage.py, HashedFilesMixin.post_process() and _post_process() — root cause (lines 229–243, 251–321). post_process() yields every result of the initial pass at lines 231–232, then yi… |
| W2 | Yes | Primary cause — django/contrib/staticfiles/storage.py, HashedFilesMixin.post_process() (lines 229–249). It yields every result from the initial _post_process() pass at line 232, then yields results again from e… |
| W3 | Yes | django/contrib/staticfiles/storage.py, HashedFilesMixin.post_process() — primary cause (lines 229–243). - It deliberately runs an initial _post_process() over all paths (231–232), then repeats _post_process() o… |

## django__django-14122

- django/db/models/sql/compiler.py — SQLCompiler.get_group_by

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary suspect — django/db/models/sql/compiler.py, SQLCompiler.get_group_by() (lines 63–147, especially 114–132). After collecting the query’s minimal grouping and selected expressions, this function unconditi… |
| B2 | Yes | django/db/models/sql/compiler.py, SQLCompiler.get_group_by() (lines 114–132): it explicitly adds columns from order_by to the group expressions. In particular, lines 128–132 add expr.get_group_by_cols() for eve… |
| B3 | Yes | django/db/models/sql/compiler.py — SQLCompiler.get_group_by() (primary cause), lines 114–132. The method explicitly builds GROUP BY from SELECT expressions and then unconditionally adds group-by columns for eve… |
| W1 | Yes | django/db/models/sql/compiler.py — SQLCompiler.get_group_by() (lines 63–147), especially 128–132. This is the direct cause. pre_sql_setup() obtains order_by and passes it into get_group_by() (lines 55–60); get_… |
| W2 | Yes | Primary — django/db/models/sql/compiler.py, SQLCompiler.get_group_by() (lines 114–135, especially 128–132). This is where the unwanted grouping is added. The method receives order_by and unconditionally appends… |
| W3 | Yes | django/db/models/sql/compiler.py, SQLCompiler.get_group_by() — primary cause. At lines 128–132, every non-reference expression in order_by contributes its get_group_by_cols() to expressions. There is no exclusi… |

## django__django-14999

- django/db/migrations/operations/models.py — RenameModel.database_forwards

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/db/migrations/operations/models.py, RenameModel.database_forwards() (lines 319–368) — primary cause. It calls alter_db_table() for the model at lines 323–328 (which is a no-op when table names match), bu… |
| B3 | Yes | django/db/migrations/operations/models.py, RenameModel.database_forwards() (lines 319–368) — primary cause. It unconditionally performs the table rename, then continues altering every incoming relation (330–347… |
| W1 | Yes | django/db/migrations/operations/models.py, RenameModel.database_forwards() (319–347) — root cause: missing early no-op when the renamed model’s db_table is unchanged; unrelated schema edits still run. 2. django… |
| W2 | Yes | django/db/migrations/operations/models.py, RenameModel.database_forwards() — primary cause (lines 319–347, especially 329–347). It always continues past alter_db_table() and calls schema_editor.alter_field() fo… |
| W3 | Yes | django/db/migrations/operations/models.py, RenameModel.database_forwards() — primary cause. Lines 319–328 always call alter_db_table() for the renamed model; even when the explicit db_table is unchanged, the me… |

## django__django-15037

- django/core/management/commands/inspectdb.py — Command.handle_inspection

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/core/management/commands/inspectdb.py, Command.handle_inspection() — primary bug. At lines 74–75 it fetches relations; at lines 118–130 it recognizes a relation and builds only the related model name, us… |
| B2 | No | django/core/management/commands/inspectdb.py, Command.handle() — root cause. Lines 118–130 choose the relation type and construct the field using relations[column_name][1] (the referenced table); they never use… |
| B3 | Yes | django/core/management/commands/inspectdb.py — Command.handle_inspection() (root cause). At lines 118–130 it chooses ForeignKey/OneToOneField and builds rel_to using only relations[column_name][1] (the referenc… |
| W1 | No | django/core/management/commands/inspectdb.py, Command.handle() — primary cause. It obtains relations at lines 74–75. Relation values carry (referenced_column, referenced_table), but lines 123–130 use only index… |
| W2 | No | django/core/management/commands/inspectdb.py, Command.handle() — primary cause. Lines 74–75 fetch relations; line 102 identifies a relation by its local column. The backend relation value contains (referenced_f… |
| W3 | No | django/core/management/commands/inspectdb.py, Command.handle() — primary cause. At lines 74–78, inspectdb obtains both relations and constraints. At lines 101–102 it recognizes a relation by source column, then… |

## django__django-15525

- django/core/serializers/base.py — build_instance

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/core/serializers/base.py, build_instance() (lines 325–346): when the incoming object has no PK and the model has both natural_key() and a natural-key manager, line 339 calls Model(data).natural_key() bef… |
| B2 | Yes | django/core/serializers/base.py — build_instance() (primary cause), lines 325–346. When a fixture object has no explicit PK and the model has a natural key, lines 339–342 construct a temporary Model(data) and c… |
| B3 | Yes | Root cause — django/core/serializers/base.py, build_instance() (lines 325–346). When a natural primary key is present, line 339 constructs a temporary model and calls its natural_key() before the instance is as… |
| W1 | Yes | django/core/serializers/base.py, build_instance() (lines 325–346), cause. At lines 339–343, the code calls Model(data).natural_key() before querying the natural-key manager on db. The deserialized FK has been r… |
| W2 | Yes | django/core/serializers/base.py, build_instance() — primary culprit (lines 325–346). For a natural-primary-key object with no fixture PK, line 339 calls Model(data).natural_key() on a temporary, unsaved instanc… |
| W3 | Yes | django/core/serializers/base.py, build_instance() — primary cause. Lines 325–346 show db is passed in, and the natural-key lookup itself correctly uses default_manager.db_manager(db) at lines 340–343. But line … |

## django__django-16082

- django/db/models/expressions.py — no function target

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | N/A | django/db/models/expressions.py — _connector_combinations (lines 523–537) is the root cause. The mixed-numeric type table maps (IntegerField, DecimalField) and (DecimalField, IntegerField) to DecimalField, but … |
| B2 | N/A | django/db/models/expressions.py — _connector_combinations and CombinedExpression._resolve_output_field() (lines 504–537, 621–665): root cause. The same-type numeric table registers MOD for Integer/Integer and D… |
| B3 | N/A | django/db/models/expressions.py — _connector_combinations (lines 523–537), with resolution in CombinedExpression._resolve_output_field() (lines 650–665). The mixed-numeric table registers Integer/Decimal and De… |
| W1 | N/A | django/db/models/expressions.py — _connector_combinations / _resolve_combined_type / CombinedExpression._resolve_output_field (primary cause). The same-type numeric table registers Combinable.MOD at lines 504–5… |
| W2 | N/A | django/db/models/expressions.py — _connector_combinations / _resolve_combined_type / CombinedExpression._resolve_output_field (primary suspect). The numeric same-type table includes Combinable.MOD (lines 504–52… |
| W3 | N/A | Primary suspect — django/db/models/expressions.py, _connector_combinations (lines 504–537). The same-type numeric registrations include Combinable.MOD at lines 512–520, but the different-type numeric registrati… |

## django__django-16116

- django/core/management/commands/makemigrations.py — Command.add_arguments, Command.handle

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | django/core/management/commands/makemigrations.py, Command.handle() — primary cause. The --check flag is captured at lines 113–115, but it does not affect self.dry_run. When changes exist, lines 250–256 call wr… |
| B2 | Yes | django/core/management/commands/makemigrations.py — Command.handle(), lines 250–256 (root cause). Once autodetector.changes() finds missing migrations, the command first calls write_to_last_migration_files() or… |
| B3 | Yes | django/core/management/commands/makemigrations.py, Command.handle() — primary cause. --check is parsed as check_changes at lines 69–74 and read at line 113, but on the changes-found path the command first calls… |
| W1 | Yes | django/core/management/commands/makemigrations.py, Command.handle() — primary cause. handle() records dry_run independently at line 106. When changes exist, lines 250–254 call write_migration_files() (or the up… |
| W2 | Yes | django/core/management/commands/makemigrations.py — Command.handle(), lines 250–256 (primary cause). Once autodetection returns changes, the command first calls write_to_last_migration_files() or write_migratio… |
| W3 | Yes | Primary suspect — django/core/management/commands/makemigrations.py, Command.handle() (lines 102–115, 229–256). --check is captured as check_changes at line 113, but the command still takes the ordinary migrati… |

## django__django-16502

- django/core/servers/basehttp.py — ServerHandler.cleanup_headers

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | No | Root cause — django/core/servers/basehttp.py: ServerHandler and WSGIRequestHandler.handle_one_request. ServerHandler (lines 113–148) only customizes request-stream handling, headers, and closing; it has no HEAD… |
| B2 | No | django/core/servers/basehttp.py — ServerHandler and WSGIRequestHandler.handle_one_request (primary cause). handle_one_request() constructs this custom handler and runs the application at lines 223–227. ServerHa… |
| B3 | No | django/core/servers/basehttp.py — ServerHandler and WSGIRequestHandler.handle_one_request() (primary cause). ServerHandler subclasses wsgiref.simple_server.ServerHandler at lines 113–114, but its overrides at l… |
| W2 | No | django/core/servers/basehttp.py — ServerHandler, lines 113–148 (primary defect). This runserver-specific handler overrides input limiting, header cleanup, and close behavior, but has no HEAD/body suppression ch… |
| W3 | No | django/core/servers/basehttp.py — ServerHandler and WSGIRequestHandler.handle_one_request() (primary). Lines 113–129 show the runserver handler merely subclasses wsgiref.simple_server.ServerHandler and adds req… |

## matplotlib__matplotlib-21568

- lib/matplotlib/dates.py — _wrap_in_tex

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | lib/matplotlib/dates.py — _wrap_in_tex (lines 594–600), called by DateFormatter.__call__ (lines 632–634): primary cause. With text.usetex=True, date strings are not passed through as ordinary text: _wrap_in_tex… |
| B2 | Yes | lib/matplotlib/dates.py, _wrap_in_tex and DateFormatter.__call__ — strongest suspect. At lines 594-600, _wrap_in_tex encloses numeric runs in \mathdefault{...} within $...$; at lines 632-634, DateFormatter appl… |
| W1 | Yes | lib/matplotlib/dates.py, _wrap_in_tex and DateFormatter.__call__ — primary cause (594-601, 632-634): the formatting policy sends punctuation such as the time-separating colon into math mode, where its spacing d… |
| W2 | Yes | lib/matplotlib/dates.py::_wrap_in_tex and DateFormatter.__call__ — lines 594-601 and 613-634. _wrap_in_tex puts date strings into math mode and splits alphabetic runs into separate math/text segments; DateForma… |
| W3 | Yes | lib/matplotlib/dates.py — _wrap_in_tex and DateFormatter.__call__ (primary cause), lines 594–601 and 632–634. With usetex=True, date labels are transformed by _wrap_in_tex; it places numeric/punctuation runs in… |

## matplotlib__matplotlib-25775

- lib/matplotlib/backends/backend_agg.py — RendererAgg.draw_text
- lib/matplotlib/backends/backend_cairo.py — RendererCairo.draw_text
- lib/matplotlib/text.py — Text.__init__, Text._reset_visual_defaults, Text.draw, Text.update_from

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | lib/matplotlib/text.py — Text.__init__, _reset_visual_defaults, and draw (lines 104–153, 155–190, 703–767). This is the primary missing per-artist state. Text initializes other visual defaults in _reset_visual_… |
| B2 | Yes | lib/matplotlib/backends/backend_agg.py — RendererAgg.draw_text (lines 200–219), primary rendering cause. For ordinary text, it explicitly passes mpl.rcParams['text.antialiased'] to font.draw_glyphs_to_bitmap (2… |
| B3 | Yes | lib/matplotlib/text.py — Text._reset_visual_defaults / Text.draw (lines 155–190, 703–769). The initializer resets the other visual properties but never initializes antialiasing (lines 155–190). draw creates a g… |
| W1 | Yes | lib/matplotlib/text.py — Text._reset_visual_defaults (lines 155–189) and Text.draw (703–771): primary defect. Text initializes color/font/layout state but has no antialiasing field or get_antialiased/set_antial… |
| W2 | Yes | lib/matplotlib/text.py — Text.__init__ / _reset_visual_defaults and Text.draw are the central missing pieces. The constructor has no antialiased parameter (lines 104–118), and _reset_visual_defaults initializes… |
| W3 | Yes | lib/matplotlib/text.py — Text initialization/drawing is the API and state-propagation root cause. Text.__init__ accepts general kwargs but initializes visual defaults without any antialias state (text.py:104–15… |

## mwaskom__seaborn-3187

- seaborn/_core/scales.py — ContinuousBase._setup
- seaborn/utils.py — locator_to_legend_entries

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | seaborn/_core/scales.py, ContinuousBase._setup — direct cause for seaborn.objects (lines 377–382). When a property gets a legend, this code obtains the tick locations and stores only axis.major.formatter.format… |
| B2 | Yes | seaborn/_core/scales.py, ContinuousBase._setup, lines 377–382 (primary for the objects API example). It gets locator positions, formats them with axis.major.formatter.format_ticks(locs), and stores only list(lo… |
| B3 | Yes | seaborn/_core/scales.py, ContinuousBase._setup (lines 377–382; formatter default at 649–652): this is the direct cause for the seaborn.objects example. It configures the axis interval and calls axis.major.forma… |
| W1 | Yes | seaborn/_core/scales.py, ContinuousBase._setup (primary for seaborn.objects) — lines 377–382 set the view interval, obtain tick locations, call axis.major.formatter.format_ticks(locs), and save only those retur… |
| W2 | Yes | seaborn/_core/scales.py, ContinuousBase._setup (lines 377–382) — primary cause for seaborn.objects. It obtains locator positions, calls axis.major.formatter.format_ticks(locs), and stores only those labels in n… |
| W3 | Yes | seaborn/_core/scales.py — ContinuousBase._setup, lines 377–382 (primary for seaborn.objects). It gets legend tick locations, calls axis.major.formatter.format_ticks(locs) and stores only locs and labels in _leg… |

## pydata__xarray-3993

- xarray/core/dataarray.py — DataArray.integrate
- xarray/core/dataset.py — Dataset.integrate

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | xarray/core/dataarray.py — DataArray.integrate (primary cause), lines 3483–3495 and 3531. Its public parameter and docstring call the argument dim, while the wrapper passes that value positionally to Dataset.in… |
| B2 | Yes | xarray/core/dataarray.py, DataArray.integrate — primary cause: the public parameter and its docstring use dim although this wrapper delegates to Dataset.integrate, whose public parameter is coord (lines above).… |
| B3 | Yes | xarray/core/dataarray.py, DataArray.integrate — primary cause, lines 3483–3495 and 3531. Its public parameter is named dim, and its docstring labels that parameter dim, although the description says it is a coo… |
| W1 | Yes | xarray/core/dataarray.py, DataArray.integrate — primary cause. Lines 3483–3485 name the first parameter dim; lines 3488–3495 and 3531 repeat that name in the note/docs and forward dim positionally to Dataset. T… |
| W2 | Yes | xarray/core/dataarray.py::DataArray.integrate — primary source (3483–3495, 3531). Its public signature names the argument dim, and its docstring also describes dim, even though the parameter description says it… |
| W3 | Yes | xarray/core/dataarray.py, DataArray.integrate — primary source of the reported inconsistency. Its public signature calls the parameter dim (dataarray.py:3483–3485), and the docstring repeats that name in the no… |

## pydata__xarray-4695

- xarray/core/dataarray.py — _LocIndexer.__getitem__

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | xarray/core/dataarray.py, _LocIndexer.__getitem__ (lines 194–199) — root cause. For dictionary-style DataArray .loc, the code calls self.data_array.sel(key) (line 199), expanding dimension names into Python key… |
| B2 | Yes | xarray/core/dataarray.py, _LocIndexer.__getitem__ (lines 194–199) — root cause. The dict key method in D2.loc[{'dim1': 'x', 'method': 'a'}] is bound to the method parameter of DataArray.sel, rather than include… |
| B3 | Yes | xarray/core/dataarray.py — _LocIndexer.__getitem__, lines 194–199 (primary cause). For dict-like keys, it executes self.data_array.sel(key) (line 199). With D2.loc[dict(dim1='x', method='a')], Python binds meth… |
| W1 | Yes | xarray/core/dataarray.py, _LocIndexer.__getitem__ (lines 194–199) — primary cause. For dictionary keys, .loc returns self.data_array.sel(key) (line 199), expanding each dimension name into a Python keyword argu… |
| W2 | Yes | xarray/core/dataarray.py, _LocIndexer.__getitem__ (lines 194–199) — primary cause. For dictionary keys, .loc ends with return self.data_array.sel(key) (line 199). With key={'dim1': 'x', 'method': 'a'}, Python b… |
| W3 | Yes | xarray/core/dataarray.py, _LocIndexer.__getitem__ (root cause), lines 194–200. For a dict key, .loc directly calls self.data_array.sel(key) (line 199). Thus D2.loc[dict(dim1='x', method='a')] becomes D2.sel(dim… |

## pylint-dev__pylint-7277

- pylint/__init__.py — modify_sys_path

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | pylint/__init__.py, modify_sys_path() — root cause ([lines 80–100](pylint/__init__.py#L80-L100)). The function documents that the first sys.path entry “will always be either "" or the working directory” (lines … |
| B2 | Yes | pylint/__init__.py, modify_sys_path() — root cause (lines 80–105). The function is intended to remove the current working directory to avoid shadow imports (lines 83–87), but unconditionally executes sys.path.p… |
| B3 | Yes | pylint/__init__.py, modify_sys_path() — direct cause (80–105, especially line 99). The function documents that the first sys.path entry “will always be either "" or the working directory” (lines 89–90), then un… |
| W1 | Yes | pylint/__init__.py, modify_sys_path() — primary cause (lines 80–105). The function documents that the first sys.path entry “will always be either "" or the working directory” (lines 89–90), then unconditionally… |
| W2 | Yes | pylint/__init__.py, modify_sys_path() (lines 80–105), especially line 99 — primary cause. Its docstring says the first entry “will always be either” "" or the working directory (lines 89–90), but the implementa… |
| W3 | Yes | pylint/__init__.py, modify_sys_path() — root cause (lines 80–105). The function documents that the first sys.path entry “will always be either "" or the working directory” (lines 89–90), then unconditionally ex… |

## pytest-dev__pytest-5262

- src/_pytest/capture.py — no function target

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | N/A | src/_pytest/capture.py — EncodedFile.__getattr__ / EncodedFile.write (lines 432–451): root cause. EncodedFile.write is a text-facing adapter: it encodes str to bytes (lines 432–434) and, on Python 3, explicitly… |
| B2 | N/A | Primary: src/_pytest/capture.py, EncodedFile.__getattr__ / EncodedFile.write (lines 425–451, especially 432–439 and 450–451). EncodedFile presents a text-writing facade: write() converts str to encoded bytes, b… |
| B3 | N/A | Highest suspect — src/_pytest/capture.py, safe_text_dupfile() / EncodedFile - safe_text_dupfile() appends b to the requested mode for a duplicated descriptor (capture.py:418–421), then wraps that binary stream … |
| W1 | N/A | src/_pytest/capture.py, EncodedFile.__getattr__ / EncodedFile.write (lines 425–451) — primary cause. EncodedFile.write encodes text to bytes and rejects bytes on Python 3 (432–439), so this wrapper presents a t… |
| W2 | N/A | src/_pytest/capture.py, EncodedFile.__getattr__ / EncodedFile.write (lines 425–451): this is the direct defect. EncodedFile is a text-facing adapter: write() encodes str to bytes (432–434) and, on Python 3, exp… |
| W3 | N/A | src/_pytest/capture.py — EncodedFile.__getattr__ / EncodedFile (lines 425–451): direct cause. EncodedFile is a text-facing wrapper: its write() encodes str to bytes, but on Python 3 explicitly rejects bytes wit… |

## pytest-dev__pytest-7982

- src/_pytest/pathlib.py — visit

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | src/_pytest/pathlib.py, visit() (lines 551–562) — cause. It yields the entries for each directory, then recurses only when entry.is_dir(follow_symlinks=False) is true (line 561). For a symlink to a directory, t… |
| B2 | Yes | src/_pytest/pathlib.py, visit() — primary cause (lines 551–562). The shared directory walker yields directory entries, then recurses only under if entry.is_dir(follow_symlinks=False) at line 561. For a symlink … |
| B3 | Yes | src/_pytest/pathlib.py, visit() — primary cause, lines 551-562, especially line 561. This shared walker controls whether directory entries are descended into. 2. src/_pytest/main.py, Session.perform_collect() —… |
| W1 | Yes | Primary suspect — src/_pytest/pathlib.py, visit() (lines 551–562), specifically line 561. The walker recurses only when entry.is_dir(follow_symlinks=False) is true. For a symlink to a directory, that check retu… |
| W2 | Yes | src/_pytest/pathlib.py, visit() — root cause. Line 561 explicitly disables following symlinks; lines 558-562 show that this condition gates recursive traversal. 2. src/_pytest/main.py, Session.perform_collect()… |
| W3 | Yes | src/_pytest/pathlib.py — visit() (lines 551–562), root cause. The explicit follow_symlinks=False at line 561 prevents recursion through directory symlinks. 2. src/_pytest/main.py — Session.perform_collect() dir… |

## scikit-learn__scikit-learn-13135

- sklearn/preprocessing/_discretization.py — KBinsDiscretizer.fit

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sklearn/preprocessing/_discretization.py, KBinsDiscretizer.fit — primary cause. At lines 168-174 it builds ascending uniform initialization and obtains cluster_centers_; lines 175-176 immediately midpoint adjac… |
| B2 | Yes | sklearn/preprocessing/_discretization.py, KBinsDiscretizer.fit — primary cause (lines 168–176). The k-means branch initializes centers in increasing order, but assumes the returned cluster_centers_ remain in th… |
| B3 | Yes | Primary: sklearn/preprocessing/_discretization.py, KBinsDiscretizer.fit (lines 165–176). The k-means path takes cluster_centers_ in the order returned by KMeans (line 174), then computes each edge between adjac… |
| W1 | Yes | Root cause — sklearn/preprocessing/_discretization.py, KBinsDiscretizer.fit, k-means branch (lines 165–176). The code takes KMeans.cluster_centers_ in the order returned (line 174) and treats adjacent entries a… |
| W2 | Yes | sklearn/preprocessing/_discretization.py — KBinsDiscretizer.fit, k-means branch (lines 165–176; especially 173–176): root cause. The branch takes km.cluster_centers_ in the order KMeans returns them and compute… |
| W3 | Yes | sklearn/preprocessing/_discretization.py, KBinsDiscretizer.fit — primary defect. In the kmeans branch, lines 165–176, the code obtains cluster_centers_ in KMeans' cluster-index order (line 174) and immediately … |

## scikit-learn__scikit-learn-13328

- sklearn/linear_model/huber.py — HuberRegressor.fit

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sklearn/linear_model/huber.py — HuberRegressor.fit (lines 253-254): calls check_X_y with the default dtype="numeric" and passes the resulting X directly to the optimizer (lines 284-287). It never requests float… |
| B2 | Yes | sklearn/linear_model/huber.py, HuberRegressor.fit and _huber_loss_and_gradient — primary cause. At lines 253–254, fit calls check_X_y without a dtype argument, then lines 284–287 passes that X unchanged into th… |
| B3 | No | Direct cause — sklearn/linear_model/huber.py::_huber_loss_and_gradient, line 93. The gradient sets X_non_outliers = -axis0_safe_slice(...). For boolean predictors, the slice remains boolean and NumPy does not s… |
| W1 | No | sklearn/linear_model/huber.py, _huber_loss_and_gradient, lines 92–95 — direct cause. Line 93 executes X_non_outliers = -axis0_safe_slice(X, ~outliers_mask, n_non_outliers). For boolean X, the slice is boolean, … |
| W2 | Yes | Primary suspect — sklearn/linear_model/huber.py, HuberRegressor.fit (lines 253–288) and _huber_loss_and_gradient (lines 92–95). fit validates X with check_X_y(..., y_numeric=True) at lines 253–254, then passes … |
| W3 | No | sklearn/linear_model/huber.py — _huber_loss_and_gradient (primary fault). At lines 92–95, the gradient forms X_non_outliers by applying unary minus to axis0_safe_slice(X, ...). For boolean X, slicing preserves … |

## scikit-learn__scikit-learn-14496

- sklearn/cluster/optics_.py — _xi_cluster, cluster_optics_xi, compute_optics_graph

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sklearn/cluster/optics_.py — compute_optics_graph (root cause): lines 437–440 validate min_samples and, for a fractional value, multiply it by n_samples and clamp to at least 2, but do not convert the result to… |
| B2 | Yes | Primary suspect — sklearn/cluster/optics_.py, compute_optics_graph (lines 437–456). _validate_size accepts fractional min_samples (lines 438–440; validator at 280–290), then the <= 1 branch multiplies the fract… |
| B3 | Yes | Root cause — sklearn/cluster/optics_.py, compute_optics_graph: OPTICS.fit passes the configured min_samples into this function (optics_.py:243–248). After validation, lines 439–440 scale fractional values with … |
| W1 | Yes | sklearn/cluster/optics_.py, compute_optics_graph — primary cause. At lines 437–440, the function validates min_samples and, for a fractional value, scales it by n_samples but leaves the result as a float: min_s… |
| W2 | Yes | Primary suspect — sklearn/cluster/optics_.py, compute_optics_graph (lines 437–440, 448–456). _validate_size accepts fractional min_samples in (0, 1] (lines 438–440), then scales it by n_samples and applies a lo… |
| W3 | Yes | sklearn/cluster/optics_.py — compute_optics_graph (root cause), lines 437–448. _validate_size permits a positive fraction, and lines 439–440 multiply that fraction by n_samples using max(2, ...) without roundin… |

## scikit-learn__scikit-learn-26194

- sklearn/metrics/_ranking.py — roc_curve

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Root cause — sklearn/metrics/_ranking.py, roc_curve (lines 1082–1086). After adding the initial (fpr, tpr) = (0, 0) point, the code constructs its threshold as thresholds[0] + 1 (line 1086). _binary_clf_curve s… |
| B2 | Yes | sklearn/metrics/_ranking.py, roc_curve — root cause (lines 973–975, especially 1082–1086). roc_curve gets the observed distinct score thresholds from _binary_clf_curve (lines 798–821), prepends the (fpr, tpr) =… |
| B3 | Yes | Primary: sklearn/metrics/_ranking.py, roc_curve (lines 1082–1086). The point (fpr, tpr) = (0, 0) is prepended at lines 1082–1085, and line 1086 fabricates its threshold as thresholds[0] + 1. For probability sco… |
| W1 | Yes | sklearn/metrics/_ranking.py, roc_curve — root cause. The API explicitly permits probability estimates as well as unbounded decision scores (_ranking.py:988-991). To add the initial (fpr, tpr) = (0, 0) point, ro… |
| W2 | Yes | sklearn/metrics/_ranking.py, roc_curve — direct cause. The function explicitly permits y_score to be probability estimates or decision values (lines 988–991). After prepending the (0, 0) point to the rates (lin… |
| W3 | Yes | sklearn/metrics/_ranking.py, roc_curve — primary cause. The function accepts probability estimates or arbitrary confidence/decision scores (_ranking.py:988–991). After _binary_clf_curve supplies thresholds at o… |

## scikit-learn__scikit-learn-9288

- sklearn/cluster/k_means_.py — k_means

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | Primary suspect — sklearn/cluster/k_means_.py, k_means() (lines 363–390). The serial and parallel branches do not give the n_init runs the same random states. In the effective_n_jobs(n_jobs) == 1 branch (lines … |
| B2 | Yes | sklearn/cluster/k_means_.py::k_means — primary cause, lines 363–390. The serial path (lines 363–378) runs all n_init attempts by repeatedly passing the same advancing RandomState object to kmeans_single. The pa… |
| B3 | Yes | sklearn/cluster/k_means_.py, k_means() — root cause. random_state is normalized at line 294, then the implementation takes two different random-seeding paths: when effective n_jobs == 1, lines 363–378 call each… |
| W1 | Yes | Primary: sklearn/cluster/k_means_.py, k_means() — lines 363–390. The serial branch (363–378) calls kmeans_single repeatedly with the same advancing random_state object. The parallel branch instead draws an arra… |
| W2 | Yes | Primary cause — sklearn/cluster/k_means_.py, k_means (lines 363–397). With effective n_jobs == 1, each restart gets the same mutable random_state object (lines 363–378), which is consumed in sequence. With n_jo… |
| W3 | Yes | Primary cause — sklearn/cluster/k_means_.py, k_means (lines 363–397). The serial branch runs each of the n_init trials using the same advancing RandomState object (lines 366–372). The parallel branch instead dr… |

## sphinx-doc__sphinx-7440

- sphinx/domains/std.py — make_glossary_term

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B2 | Yes | sphinx/domains/std.py, make_glossary_term() (lines 276–308) — primary cause. It obtains the displayed text at lines 281–284, then registers the object with std.note_object('term', termtext.lower(), ...) at line… |
| B3 | Yes | sphinx/domains/std.py, make_glossary_term() — primary cause. At lines 307–308 it calls std.note_object('term', termtext.lower(), ...), explicitly lowercasing every glossary term before registration. 2. sphinx/d… |
| W1 | Yes | Immediate cause — sphinx/domains/std.py, make_glossary_term() (lines 276–309), especially line 308. Every glossary term is registered with termtext.lower() as its standard-domain object name. Thus MySQL and mys… |
| W2 | Yes | sphinx/domains/std.py::make_glossary_term — primary cause (lines 276–309). Glossary terms are registered with std.note_object('term', termtext.lower(), ...) at line 308. Thus MySQL and mysql are both registered… |

## sphinx-doc__sphinx-7462

- sphinx/domains/python.py — _parse_annotation.unparse
- sphinx/pycode/ast.py — unparse

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sphinx/domains/python.py::_parse_annotation.unparse — root cause (lines 91–124, especially 116–122). The tuple branch initializes result = [], appends a rendered element and separator only for each node.elts en… |
| B2 | No | sphinx/domains/python.py::_parse_annotation — lines 116–122 (root cause). Its tuple handling removes a presumed trailing comma without checking whether any element was emitted. In Tuple[()], the enclosing ast.S… |
| B3 | Yes | sphinx/domains/python.py::_parse_annotation.unparse — direct root cause (lines 91–124, especially 116–122). The ast.Tuple branch initializes result = [], then appends a comma after each element and unconditiona… |
| W1 | Yes | sphinx/domains/python.py::_parse_annotation.unparse — root cause (lines 110–122). The ast.Subscript branch at lines 110–115 renders Tuple[()] by calling unparse(node.slice). In the Python 3.8-era AST, the empty… |
| W2 | Yes | sphinx/domains/python.py — _parse_annotation()’s nested unparse() (primary cause), lines 91–122. The ast.Tuple branch initializes result = [] (line 117), appends output and a comma only while iterating elements… |
| W3 | Yes | sphinx/domains/python.py, _parse_annotation() / nested unparse() — direct cause. Lines 116–122 assume every tuple has at least one element. The empty tuple used in Tuple[()] violates that assumption. The surrou… |

## sphinx-doc__sphinx-9230

- sphinx/util/docfields.py — DocFieldTransformer.transform

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sphinx/util/docfields.py — DocFieldTransformer.transform(), lines 298–307 (root cause). For typed fields such as Python :param, the inline syntax :param type name: is parsed with fieldarg.split(None, 1). That s… |
| B2 | Yes | sphinx/util/docfields.py — DocFieldTransformer.transform() (primary cause), lines 298–307. The comment at lines 298–299 explicitly supports :param type name:. At lines 301–302, fieldarg.split(None, 1) naively s… |
| B3 | Yes | Root cause — sphinx/util/docfields.py, DocFieldTransformer.transform() (lines 298–307). When a typed field uses the combined form :param type name:, the transformer parses the field argument with fieldarg.split… |
| W1 | Yes | sphinx/util/docfields.py, DocFieldTransformer.transform() — primary cause (298-307, especially 301). The whitespace split assumes the type itself contains no whitespace; nested/composite type syntax such as dic… |
| W2 | Yes | sphinx/util/docfields.py — DocFieldTransformer.transform() (primary cause), lines 298–307. This code supports the compact :param type name: form, but line 301 does fieldarg.split(None, 1): it treats the first w… |
| W3 | Yes | sphinx/util/docfields.py — DocFieldTransformer.transform() (root cause), especially lines 298–307. For typed fields, the code supports :param type name: by doing argtype, argname = fieldarg.split(None, 1) at li… |

## sphinx-doc__sphinx-9281

- sphinx/util/inspect.py — object_description

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | No | sphinx/util/inspect.py, stringify_signature() and object_description() — primary cause. At lines 738–743, signature formatting appends object_description(param.default); at lines 460–467, object_description() c… |
| B2 | Yes | sphinx/util/inspect.py — object_description() (primary root cause), lines 433–467. This helper falls through to Python repr(object) at line 461 for values it does not specially handle. An Enum member's repr is … |
| B3 | No | Primary suspect — sphinx/util/inspect.py: stringify_signature() and object_description() (709–758, especially 738–743; 433–467). The signature formatter sends every non-empty parameter default to object_descrip… |
| W1 | Yes | sphinx/util/inspect.py, object_description() — primary cause. For ordinary values it calls repr(object) at lines 460–467 and only strips memory addresses/newlines; it has no Enum-specific rendering. An Enum's r… |
| W2 | Yes | sphinx/util/inspect.py, object_description() — primary cause. Lines 433–467 define a general repr helper; after collection-specific cases, lines 460–467 call repr(object) and only sanitize addresses/newlines. A… |
| W3 | Yes | sphinx/util/inspect.py — object_description() (lines 433–467), used by stringify_signature() (lines 735–744). This is the direct cause. Signature formatting sends every non-empty parameter default to object_des… |

## sympy__sympy-14976

- sympy/printing/pycode.py — no function target

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B2 | N/A | sympy/printing/pycode.py, MpmathPrinter (lines 314-333): primary defect; it preserves SymPy Float precision but has no _print_Rational override. 2. sympy/printing/str.py, _print_Rational (lines 594-600): inheri… |
| B3 | N/A | sympy/printing/pycode.py, MpmathPrinter._print_Rational (missing), lines 314–332. This is the primary defect: the class has a precision-preserving _print_Float at lines 325–332, but no corresponding rational ov… |
| W3 | N/A | sympy/printing/pycode.py — MpmathPrinter (lines 314–332; especially 314–325). This is the primary defect. lambdify(..., 'mpmath') selects this printer, but the class only adds a special _print_Float implementat… |

## sympy__sympy-16792

- sympy/utilities/codegen.py — CodeGen.routine

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sympy/utilities/codegen.py — CodeGen.routine (primary cause), lines 697–714 and 719–745. The array-dimension inference only covers expression symbols, while the redundant-argument branch at lines 735–742 drops … |
| B2 | Yes | sympy/utilities/codegen.py, CodeGen.routine — root cause (lines 697–714, 719–743). Array metadata is inferred only from arrays occurring in the expression: array_symbols is populated from expressions.atoms(...)… |
| B3 | Yes | Primary suspect — sympy/utilities/codegen.py, CodeGen.routine (lines 642–654, 697–714, 719–743). The routine infers argument symbols from the expression at lines 642–654. It attaches array dimensions only to sy… |
| W1 | Yes | Primary suspect — sympy/utilities/codegen.py, CodeGen.routine (lines 642–653, 695–714, 719–743). The routine infers array dimensions by scanning MatrixSymbol/Indexed occurrences in the expressions (array_symbol… |
| W2 | Yes | sympy/utilities/codegen.py, CodeGen.routine — root cause (lines 642–653, 697–714, 719–743). The routine discovers candidate symbols from the expression’s free symbols at lines 642–653. It builds array_symbols o… |
| W3 | Yes | sympy/utilities/codegen.py — CodeGen.routine (primary cause), especially lines 697–714 and 719–745. The routine builder derives array metadata only for array symbols found in the expression (expressions.atoms(M… |

## sympy__sympy-23534

- sympy/core/symbol.py — symbols

| Run | Function hit | First suspect excerpt |
|---|---|---|
| B1 | Yes | sympy/core/symbol.py, symbols (lines 586, 792–796; especially 794): direct cause. The recursive call needs to propagate cls as well as args. 2. sympy/core/tests/test_symbol.py, symbol tests (lines 234–248 and 2… |
| B2 | Yes | Primary suspect — sympy/core/symbol.py, symbols() iterable branch (lines 792–796). When names is a non-string iterable, the function recursively calls symbols(name, args) at line 794 but does not forward cls. T… |
| B3 | Yes | sympy/core/symbol.py, symbols() — cause; lines 792–796 (especially 794). The iterable-input branch recursively processes each name with symbols(name, args), but cls is a separate keyword-only parameter (line 58… |
| W1 | Yes | sympy/core/symbol.py, symbols() — direct cause. The iterable-input branch at lines 792–796 recurses with symbols(name, args), but cls is a separate, explicitly consumed parameter in the signature at line 586. I… |
| W2 | Yes | sympy/core/symbol.py, symbols() — root cause (lines 792–796). The non-string-input path iterates over the supplied container and recursively calls symbols(name, args) at line 794, but does not pass the already … |
| W3 | Yes | sympy/core/symbol.py — symbols, iterable-input branch (root cause), lines 792–796. When names is a tuple, this branch recursively evaluates each member with symbols(name, args) (line 794), but cls is an explici… |
