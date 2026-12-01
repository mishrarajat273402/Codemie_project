import pytest
from playwright.sync_api import Page

# NOTE:
# - Reuses shared tests/e2e/conftest.py (SetupError + hookwrapper live there).
# - Uses only verified selectors provided by the human.
# - Does not assert finished/unfinished UI text or attachment UI state (needs view-source).
# - AC9 is manual note only per decision: LLD is authoritative; no CSRF fields are added.
# - tests/fixtures/sample.txt must exist locally for AC7/AC8 but must NOT be committed.

SAMPLE_UPLOAD_PATH = "tests/fixtures/sample.txt"


@pytest.mark.AC1
def test_ac1_get_finished_returns_405(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC1 task")

    r = page.context.request.get(url(f"/finished/{task_id}"), max_redirects=0)
    assert r.status == 405


@pytest.mark.AC2
def test_ac2_post_finished_returns_302_location_root(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC2 task")

    r = page.context.request.post(url(f"/finished/{task_id}"), max_redirects=0)
    assert r.status == 302
    assert r.headers.get("location", "").endswith("/")


@pytest.mark.AC3
def test_ac3_get_unfinished_returns_405(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC3 task")

    # setup finished via POST (state verification is not automated)
    page.context.request.post(url(f"/finished/{task_id}"), max_redirects=0)

    r = page.context.request.get(url(f"/unfinished/{task_id}"), max_redirects=0)
    assert r.status == 405


@pytest.mark.AC4
def test_ac4_post_unfinished_returns_302_location_task_detail(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC4 task")

    # setup finished via POST (state verification is not automated)
    page.context.request.post(url(f"/finished/{task_id}"), max_redirects=0)

    r = page.context.request.post(url(f"/unfinished/{task_id}"), max_redirects=0)
    assert r.status == 302
    assert r.headers.get("location", "").endswith(f"/task/{task_id}")


@pytest.mark.AC5
def test_ac5_get_delete_returns_405_and_task_detail_200(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC5 task")

    r = page.context.request.get(url(f"/delete/{task_id}"), max_redirects=0)
    assert r.status == 405

    detail = page.context.request.get(url(f"/task/{task_id}"), max_redirects=0)
    assert detail.status == 200


@pytest.mark.AC6
def test_ac6_post_delete_returns_302_and_detail_404(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("AC6 task")

    r = page.context.request.post(url(f"/delete/{task_id}"), max_redirects=0)
    assert r.status == 302
    assert r.headers.get("location", "").endswith("/")

    detail = page.context.request.get(url(f"/task/{task_id}"), max_redirects=0)
    assert detail.status == 404


def _create_task_with_attachment(page: Page, url) -> int:
    # Uses only verified selectors + #upload_file on /addtask.
    page.goto(url("/addtask"))
    page.locator("#title").fill("task with attachment")
    page.locator("textarea#desc").fill("desc")
    page.locator("#deadline").fill("01.01.2030 12:00")
    # do not fill #time_offset (hidden)
    page.set_input_files("#upload_file", SAMPLE_UPLOAD_PATH)
    page.locator("#submit").click()
    assert "/task/" in page.url
    return int(page.url.rstrip("/").split("/task/")[-1])


@pytest.mark.AC7
def test_ac7_get_delete_file_returns_405(
    page: Page, url, unique_creds, register_user, login
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = _create_task_with_attachment(page, url)

    r = page.context.request.get(url(f"/delete_file/{task_id}"), max_redirects=0)
    assert r.status == 405
    # attachment unchanged state check: NOT AUTOMATED (needs task page view-source)


@pytest.mark.AC8
def test_ac8_post_delete_file_returns_302(
    page: Page, url, unique_creds, register_user, login
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = _create_task_with_attachment(page, url)

    r = page.context.request.post(url(f"/delete_file/{task_id}"), max_redirects=0)
    assert r.status == 302
    # attachment cleared state check: NOT AUTOMATED (needs task page view-source)


@pytest.mark.AC9
def test_ac9_manual_note_only():
    pytest.skip(
        "AC9 is manual note only: GAP-3 LLD is authoritative and states no CSRF fields are added."
    )


@pytest.mark.NONAC
def test_nonac_cross_user_post_delete_file_redirects_not_404(
    page: Page, url, unique_creds, register_user, login
):
    # Intentional exception: cross-user POST /delete_file redirects with a flash and is NOT 404.
    # Status-only check; flash text is not asserted (login flash selector only verified).
    user_a = unique_creds["userA"]
    user_b = unique_creds["userB"]

    register_user(user_a["username"], user_a["password"])
    login(user_a["username"], user_a["password"])
    task_id = _create_task_with_attachment(page, url)

    page.context.clear_cookies()
    register_user(user_b["username"], user_b["password"])
    login(user_b["username"], user_b["password"])

    r = page.context.request.post(url(f"/delete_file/{task_id}"), max_redirects=0)
    assert r.status == 302

    # Note: @pytest.mark.NONAC is not registered (harmless PytestUnknownMarkWarning).
