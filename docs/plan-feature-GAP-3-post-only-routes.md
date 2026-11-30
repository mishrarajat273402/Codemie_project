# Plan: GAP-3 POST-only state-changing routes (FLASKTODO-8)

Branch: `feature/GAP-3-post-only-routes`

Story: **FLASKTODO-8** — GAP-3: Make state-changing task routes POST-only (finish/unfinish/delete/delete_file)

Repo scope: mishrarajat273402/Codemie_project@main (item 2 already merged)

This plan is locked to the approved scope from the chat:
- Stage A (inspection) completed: `delete_file` uses `os.remove` and clears DB fields only after successful disk deletion; therefore tests must create a real file on disk.
- Stage B: tests-only changes in `tests/test_gap8_authenticated.py`
- Stage C: route and template changes (no CSRF enforcement)

> Note: Exact decorator line numbers in `app/main/routes.py` are not included here because the plan is driven by verified `grep -n` evidence provided in chat.

---

## Verified evidence (authoritative from local grep)

### `abort(404)` in `app/main/routes.py`
- Lines: **84, 165, 174, 187, 210**

### `tests/test_gap8_authenticated.py` structure
- Helpers:
  - `def _register(...)` at line **13**
  - `def _login(...)` at line **30**
  - `def _extract_task_id_from_location(...)` at line **46**
- Existing cross-user tests:
  - `test_us4_cross_user_finish_does_not_change_state` at **306**
  - `test_us4_cross_user_unfinish_redirects_to_index` at **338**
  - `test_us4_cross_user_delete_does_not_delete` at **367**
- Line targets for edits:
  - GET→POST changes at **182, 206, 208, 233, 345, 401**
  - Cross-user GET updates at **320, 352, 379**

### Verified redirect expectations (main)
- POST `/finished/<id>` → **302** to `/`
- POST `/delete/<id>` → **302** to `/`
- POST `/unfinished/<id>` → **302** to `/task/<id>`

### Verified template line targets
- `app/templates/index.html`: **L21, L30**
- `app/templates/task.html`: **L11, L20, L24, L26**

---

## Stage B (tests only) — implementation plan

### B1) Replace GET calls with POST at specific verified lines
Modify `tests/test_gap8_authenticated.py`:
- Line **182**: change to POST for `/finished/<id>`
- Line **206**: change to POST for `/finished/<id>` (setup)
- Line **208**: change to POST for `/unfinished/<id>`
- Line **233**: change to POST for `/delete/<id>`
- Line **345**: change to POST for `/finished/<id>` (setup)
- Line **401**: change to POST for `/finished/<id>` (setup)

### B2) Cross-user tests: GET should be 405; POST should be 404; state unchanged
Modify existing cross-user tests in `tests/test_gap8_authenticated.py`:
- At line **320** (cross-user finish):
  - Existing GET assertion becomes `== 405`
  - Add POST request asserting `== 404`
  - Re-query task and assert state unchanged
- At line **352** (cross-user unfinish):
  - Existing GET assertion becomes `== 405`
  - Add POST request asserting `== 404`
  - Re-query task and assert state unchanged
- At line **379** (cross-user delete):
  - Existing GET assertion becomes `== 405`
  - Add POST request asserting `== 404`
  - Re-query and assert task still exists

### B3) Add `/delete_file/<id>` tests (owner + cross-user)
Add new tests into `tests/test_gap8_authenticated.py`:

Owner tests:
- Owner GET `/delete_file/<id>` expects **405** and attachment unchanged.
- Owner POST `/delete_file/<id>` expects **302** and clears attachment.
  - Must create a real dummy file at `Settings.UPLOAD_FOLDER/<user_id>/<file_path>` before POST.
  - Cleanup: delete the dummy file in a `finally` block if it still exists.

Cross-user tests:
- Cross-user GET `/delete_file/<idA>` expects **405** and attachment unchanged.
- Cross-user POST `/delete_file/<idA>` expects **404** (due to `abort(404)` on non-owner) and attachment unchanged.

### Expected outcome after Stage B only (no app changes yet)
Run:
```bash
python -m pytest -v --tb=short
```
Expected: **7 failures** until Stage C:
- 5 failures from new/updated **GET→405** expectations
- 2 failures from `/delete_file` POST tests (route still GET-only pre-Stage C)

---

## Stage C (app + templates) — implementation plan

### C1) Routes: enforce POST-only methods
Modify `app/main/routes.py`:
- `/finished/<int:id>`: restrict to POST only (remove GET)
- `/unfinished/<int:id>`: restrict to POST only (remove GET)
- `/delete/<int:id>`: restrict to POST only (remove GET)
- `/delete_file/<int:id>`: add POST, remove GET (POST-only)

Keep handler behavior unchanged, including `abort(404)` non-owner enforcement.

### C2) Templates: replace state-changing links with POST forms
Modify:
- `app/templates/index.html` at **L21, L30**: replace done/finish links with POST forms.
- `app/templates/task.html` at **L11, L20, L24, L26**: replace delete_file, finish/unfinish, delete links with POST forms.

CSRF enforcement is explicitly out of scope for GAP-3.

---

## Traceability

| Task | Story | Gap | Files |
|---|---|---|---|
| B1 | FLASKTODO-8 | GAP-3 | `tests/test_gap8_authenticated.py` |
| B2 | FLASKTODO-8 | GAP-3 | `tests/test_gap8_authenticated.py` |
| B3 | FLASKTODO-8 | GAP-3 | `tests/test_gap8_authenticated.py` |
| C1 | FLASKTODO-8 | GAP-3 | `app/main/routes.py` |
| C2 | FLASKTODO-8 | GAP-3 | `app/templates/index.html`, `app/templates/task.html` |
