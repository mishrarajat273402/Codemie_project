# Plan: GAP-8 authenticated tests (Top 3 item 1)

Branch: `feature/GAP-8-authenticated-tests`

Scope: **tests-only** (no changes under `app/`).

## Code-step results recorded (confirmed)
- XFAIL test result: **XFAIL** — `BuildError` raised as expected when cross-user GET `/edit/<idA>` triggers `url_for("index")` with no matching endpoint.
- TESTING config: confirmed `TESTING = True` in `tests/conftest.py` `TestConfig`.
- CSRF: `WTF_CSRF_ENABLED = False` added to `TestConfig` to allow form POSTs without CSRF tokens in tests.
- Login redirect Location: ends with **`"/"`** (not `/index`).
- XFAIL cause (confirmed): `app/main/routes.py` line 84 is `return redirect(url_for("index"))` and the test run confirms this causes the `BuildError` in testing.

## Step 1 — Plan (GAP-8, tests-first; tests/ only)

### T-1 (US-1 / GAP-8): Test config tweak for CSRF (DONE)
- Files modified (tests-only):
  - `tests/conftest.py`
- What changed: only added `WTF_CSRF_ENABLED = False` under `TestConfig`.
- Status: **DONE**

### T-2 (US-1 / GAP-8): Register/login + protected page access tests
- Files (tests-only):
  - `tests/test_gap8_authenticated.py` (already created on branch)
- Tests:
  1. POST `/auth/register` valid form → 302 redirect to `/auth/login`
  2. POST `/auth/login` valid creds → 302 redirect to `/` (confirmed)
  3. anon GET `/addtask` → 302 Location contains `/auth/login` (do not assert full next)
  4. authed GET `/addtask` → 200

### T-3 (US-2 / GAP-8): Create task + view detail tests
- Files:
  - `tests/test_gap8_authenticated.py`
- Tests:
  1. authed POST `/addtask` with valid fields incl `time_offset` → 302 redirect to `/task/<id>`
  2. authed GET `/task/<id>` → 200 and HTML contains the task title

### T-4 (US-3 / GAP-8): Edit/finish/unfinish/delete “own task” tests (redirect targets updated to `/`)
- Files:
  - `tests/test_gap8_authenticated.py`
- Tests:
  1. authed POST `/edit/<id>` updated title/desc → 302 redirect `/task/<id>`
  2. authed GET `/finished/<id>` → 302 redirect to `/` and DB finished=True
  3. authed GET `/unfinished/<id>` → 302 redirect `/task/<id>` and DB finished=False
  4. authed GET `/delete/<id>` → 302 redirect to `/` and task deleted

### T-5 (US-4 / GAP-8): Cross-user authorization tests + required xfail (redirect targets updated to `/`)
- Files:
  - `tests/test_gap8_authenticated.py`
- Tests:
  1. userB GET `/task/<idA>` → 302 redirect to `/` (and flash “There is no such task.”)
  2. XFAIL userB GET `/edit/<idA>`:
     - `xfail(strict=True, raises=BuildError, reason="Known defect (GAP-13): edit_task uses url_for('index') (app/main/routes.py L84). Observed: raises BuildError when cross-user GET /edit/<idA> is requested.")`
  3. userB GET `/finished/<idA>` (task starts finished=False) → 302 redirect to `/` and DB remains finished=False
  4. userB GET `/unfinished/<idA>` (task starts finished=True) → 302 redirect to `/`
  5. userB GET `/delete/<idA>` → 302 redirect to `/` and task still exists

## Definition of Done
- All non-xfail tests pass.
- The xfail test reports XFAIL (not XPASS).
- No changes under `app/`.
- CSRF disabled in tests (`WTF_CSRF_ENABLED = False`) so POST-based tests are stable.

## Traceability
- Jira: FLASKTODO-3, FLASKTODO-4, FLASKTODO-5, FLASKTODO-6
- Gap: GAP-8
