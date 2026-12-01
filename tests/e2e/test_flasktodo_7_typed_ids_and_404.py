import pytest
from playwright.sync_api import Page, expect

# Flash selector:
# Verified on login/register pages only (human pasted).
# Unverified on index page and 404.html (human note).
# Therefore:
# - "no flash" assertions in AC3/AC4/AC6 are not covered.
# - AC6 index-page flash assertion is UNVERIFIED until confirmed by a run and/or HTML.
FLASH_SELECTOR = "div.alert[role='alert']"


@pytest.mark.AC1
def test_ac1_typed_id_converters_reject_non_integer_ids(
    page: Page, url, unique_creds, register_user, login
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])

    resp = page.context.request.get(url("/task/abc"), max_redirects=0)
    assert resp.status == 404


@pytest.mark.AC2
def test_ac2_typed_converters_apply_to_uploads_and_delete_file(
    page: Page, url, unique_creds, register_user, login
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])

    r1 = page.context.request.get(url("/uploads/abc/some.pdf"), max_redirects=0)
    assert r1.status == 404

    r2 = page.context.request.get(url("/delete_file/abc"), max_redirects=0)
    assert r2.status == 404


@pytest.mark.AC3
def test_ac3_missing_task_returns_404(
    page: Page, url, unique_creds, register_user, login
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])

    resp = page.context.request.get(url("/task/999999"), max_redirects=0)
    assert resp.status == 404
    # "no longer flashes+redirects" is NOT asserted; flash behavior on 404 page is unverified.


@pytest.mark.AC4
def test_ac4_cross_user_task_detail_returns_404_not_302(
    page: Page, url, unique_creds, register_user, login, create_task
):
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("A task")

    page.context.clear_cookies()
    register_user(unique_creds["userB"]["username"], unique_creds["userB"]["password"])
    login(unique_creds["userB"]["username"], unique_creds["userB"]["password"])

    resp = page.context.request.get(url(f"/task/{task_id}"), max_redirects=0)
    assert resp.status == 404
    # "no longer flashes+redirects" is NOT asserted; flash behavior on 404 page is unverified.


@pytest.mark.AC5
def test_ac5_cross_user_finish_unfinish_delete_post_return_404(
    page: Page, url, unique_creds, register_user, login, create_task
):
    # AC5 source: updated Jira text provided by human specifies POST routes -> 404.
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("A task")

    page.context.clear_cookies()
    register_user(unique_creds["userB"]["username"], unique_creds["userB"]["password"])
    login(unique_creds["userB"]["username"], unique_creds["userB"]["password"])

    r1 = page.context.request.post(url(f"/finished/{task_id}"), max_redirects=0)
    assert r1.status == 404

    r2 = page.context.request.post(url(f"/unfinished/{task_id}"), max_redirects=0)
    assert r2.status == 404

    r3 = page.context.request.post(url(f"/delete/{task_id}"), max_redirects=0)
    assert r3.status == 404


@pytest.mark.AC6
def test_ac6_edit_split_guard_cross_user_404_and_own_finished_redirect_with_flash(
    page: Page, url, unique_creds, register_user, login, create_task
):
    # user A owns task
    register_user(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    task_id = create_task("Editable task")

    # cross-user edit -> 404
    page.context.clear_cookies()
    register_user(unique_creds["userB"]["username"], unique_creds["userB"]["password"])
    login(unique_creds["userB"]["username"], unique_creds["userB"]["password"])

    cross_user = page.context.request.get(url(f"/edit/{task_id}"), max_redirects=0)
    assert cross_user.status == 404
    # "no flash is set" is NOT asserted; flash behavior on 404 page is unverified.

    # mark finished via POST (explicitly included)
    page.context.clear_cookies()
    login(unique_creds["userA"]["username"], unique_creds["userA"]["password"])
    page.context.request.post(url(f"/finished/{task_id}"), max_redirects=0)

    # GET edit should redirect (AC6 does not specify exact redirect code)
    own_edit = page.context.request.get(url(f"/edit/{task_id}"), max_redirects=0)
    assert own_edit.status in (301, 302, 303, 307, 308)

    # UI flash check: selector is unverified on index page (verified on login/register only)
    page.goto(url(f"/edit/{task_id}"))
    expect(page).to_have_url(url("/"))
    expect(page.locator(FLASH_SELECTOR)).to_contain_text(
        "There is no such task or is marked as finished."
    )
