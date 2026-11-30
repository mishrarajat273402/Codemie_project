# Plan: US-1 (GAP-6, GAP-13) — Typed task IDs + 404s + edit_task guard split

Repository: `mishrarajat273402/Codemie_project`
Base branch: `main`
Plan branch: `feature/GAP-6-13-typed-ids-404s`

## Approved US-1 text (verbatim source of truth)

**US-1: Typed task IDs + 404 (not "/" redirect) for missing/unauthorized tasks; fix edit_task guard so only finished-own-task redirects**

**Gap IDs: GAP-6, GAP-13**

**Story:** As an authenticated user, I want task routes to only accept integer IDs and I want missing tasks and other users' tasks to return HTTP 404 (instead of redirecting to "/"), so that broken links and unauthorized access are handled correctly without leaking task existence; and I want cross-user /edit/<id> to no longer raise a BuildError, while still keeping the existing redirect+flash behavior when I try to edit my own finished task.

**Acceptance criteria:**

Typed ID converters reject non-integer IDs on task routes. GET /task/abc returns 404. Achieved by <int:id> converters on /task/, /edit/, /finished/, /unfinished/, /delete/, /delete_file/, and /uploads/<id>/<file_name>.

Missing task returns 404 and does not flash or redirect (task detail). GET /task/int:id for a non-existent id returns 404, and the flash at L162 and redirect at L163 are not executed.

Other user's task returns 404 and does not flash or redirect (task detail). User B's GET /task/int:id_of_T returns 404, not 302 to "/".

Other user's task returns 404 for finish, unfinish, and delete, with no flash+redirect. User B's GET /finished/, /unfinished/, or /delete/ on user A's task returns 404. The flash+redirect lines are removed in task_finished (L172-L173), task_unfinished (L186-L187), and delete_task (L210-L211).

edit_task split guard. User B's GET /edit/int:id_of_T returns 404, no flash is set, and abort(404) is used. User A's GET /edit/int:id_of_T on their own finished task redirects to the main index with flash "There is no such task or is marked as finished.", using url_for("main.index"). No BuildError is raised.

Test updates in tests/test_gap8_authenticated.py: the four cross-user tests (task_detail, finish, unfinish, delete) change from 302 to 404. The flash assertion is removed from test_us4_cross_user_task_detail_redirects_to_index. The xfail marker is removed from test_us4_cross_user_edit_task_xfail_build_error, which asserts 404.


Out of scope: changing HTTP methods to POST-only (GAP-2/GAP-3).

Then, state explicitly:

/uploads/int:id/<file_name> and /delete_file/int:id take the typed converter only. Their missing or other-user behavior keeps flash+redirect, and is not changed to 404 by this story.

T-1 tests are expected to fail until T-2 to T-4 are applied. This is the intended tests-first order, not a regression.

---

## Repo evidence (verified on `main`)

- File exists: `app/main/routes.py`
- Existing test files: `tests/conftest.py`, `tests/test_routes.py`, `tests/test_task.py`, `tests/test_user.py`
- `tests/test_gap8_authenticated.py` exists (per user direction; verify contents before editing)

Known line-number anchors on `main` (from user-provided verified L-numbers):
- `task_detail`: flash L162, redirect L163
- `task_finished`: L172–L173
- `task_unfinished`: L186–L187
- `delete_task`: L210–L211
- `edit_task` guard: L82–L86

---

## Explicit behavior for `/uploads/<int:id>/<file_name>` and `/delete_file/<int:id>`

Per US-1, this story applies **typed ID converters only** to these routes:
- `/uploads/<int:id>/<file_name>`
- `/delete_file/<int:id>`

Their behavior for **missing tasks or other-user tasks remains unchanged** (keeps current flash+redirect); they are **not** changed to 404 by this story.

---

## Tasks (ordered; app runs after each; tests-first where possible)

### T-1 — Update cross-user tests in `tests/test_gap8_authenticated.py` to expect 404
- **Story:** US-1
- **Gap IDs:** GAP-6, GAP-13
- **Description:** Implement the “Test updates…” acceptance criteria in US-1.
- **Files:**
  - Modify: `tests/test_gap8_authenticated.py`
- **Tests to change (per US-1):**
  - Four cross-user tests (task_detail, finish, unfinish, delete): expected **302 → 404**
  - Remove flash assertion from `test_us4_cross_user_task_detail_redirects_to_index`
  - Remove xfail marker from `test_us4_cross_user_edit_task_xfail_build_error`; assert **404**
- **Note:** These T-1 tests are expected to fail until T-2 to T-4 are applied (tests-first order).
- **Dependencies:** None

### T-2 — Add `abort` import and `<int:id>` converters (typed ID enforcement)
- **Story:** US-1
- **Gap IDs:** GAP-6, GAP-13
- **Description:** Implement “Typed ID converters…” acceptance criterion.
- **Files:**
  - Modify: `app/main/routes.py`
- **Changes:**
  - Add `abort` to `from flask import (...)`
  - Update route decorators:
    - `/task/<id>` → `/task/<int:id>`
    - `/edit/<id>` → `/edit/<int:id>`
    - `/finished/<id>` → `/finished/<int:id>`
    - `/unfinished/<id>` → `/unfinished/<int:id>`
    - `/delete/<id>` → `/delete/<int:id>`
    - `/delete_file/<id>` → `/delete_file/<int:id>` (typed only; behavior unchanged)
    - `/uploads/<id>/<file_name>` → `/uploads/<int:id>/<file_name>` (typed only; behavior unchanged)
- **Dependencies:** None

### T-3 — Enforce 404 (no flash, no redirect) for missing/other-user task in `task_detail`
- **Story:** US-1
- **Gap IDs:** GAP-6, GAP-13
- **Description:** Implement “Missing task returns 404…” and “Other user's task returns 404…” for task detail.
- **Files:**
  - Modify: `app/main/routes.py`
- **Changes:**
  - In `task_detail(id)`: if task missing or `task.author != current_user`, use `abort(404)` so L162/L163 flash+redirect are not executed.
- **Dependencies:** T-2

### T-4 — Enforce 404 for cross-user finish/unfinish/delete; split `edit_task` guard
- **Story:** US-1
- **Gap IDs:** GAP-6, GAP-13
- **Description:** Implement remaining 404 behaviors and `edit_task` split guard; remove BuildError.
- **Files:**
  - Modify: `app/main/routes.py`
- **Changes:**
  - `task_finished(id)`: missing/other-user → `abort(404)` (replace L172–L173 flash+redirect)
  - `task_unfinished(id)`: missing/other-user → `abort(404)` (replace L186–L187)
  - `delete_task(id)`: missing/other-user → `abort(404)` (replace L210–L211)
  - `edit_task(id)`:
    - If task missing OR other-user: `abort(404)` and **no flash**
    - Else if `task.finished is True` (own finished task): keep flash message and redirect to `url_for("main.index")`
    - Ensure no BuildError is raised
- **Dependencies:** T-2

### T-5 — Run full test suite; adjust any non-US-1 tests impacted (only if required)
- **Story:** US-1
- **Gap IDs:** GAP-6, GAP-13
- **Description:** Run `pytest`; update any other tests that assumed 302 redirects to align with US-1.
- **Files:** Only as indicated by failures (e.g., `tests/test_routes.py`, `tests/test_task.py`).
- **Dependencies:** T-3, T-4

---

## Pre-coding checks (must be completed before merging)

1. Confirm exact test function names and structure in `tests/test_gap8_authenticated.py` before editing.
2. Confirm `TESTING=True` in test configuration so 404 behavior is consistent.
3. Confirm fixture names used by `tests/test_gap8_authenticated.py` (e.g., `client`, login helpers) so cross-user setup is correct.

---

## Traceability table

| Task ID | Story ID | Gap ID | Files | Tests | Effort |
|---|---|---|---|---|---|
| T-1 | US-1 | GAP-6, GAP-13 | `tests/test_gap8_authenticated.py` | Update 4 cross-user tests to 404; remove flash assertion; remove xfail and assert 404 | S |
| T-2 | US-1 | GAP-6, GAP-13 | `app/main/routes.py` | Typed converters + `abort` import | S |
| T-3 | US-1 | GAP-6, GAP-13 | `app/main/routes.py` | `task_detail` missing/other-user → 404 (no flash/redirect) | S |
| T-4 | US-1 | GAP-6, GAP-13 | `app/main/routes.py` | finish/unfinish/delete cross-user → 404; edit_task split guard; own-finished redirects to `main.index` | S |
| T-5 | US-1 | GAP-6, GAP-13 | tests as needed | Fix any remaining assertions impacted by 404 vs 302 | S/M |
