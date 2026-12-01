import os
import re

import pytest

from app.models import Task
from config import Settings


# GAP-8: Authenticated end-to-end tests for task flows and authorization.
# Tests are written with the Flask test client (no browser automation).


def _register(client, username: str, password: str):
    """Register a user via POST /auth/register.

    Field names verified in app/auth/forms.py:
      - RegistrationForm: username, password, password2
    """
    return client.post(
        "/auth/register",
        data={
            "username": username,
            "password": password,
            "password2": password,
        },
        follow_redirects=False,
    )


def _login(client, username: str, password: str):
    """Login via POST /auth/login.

    Field names verified in app/auth/forms.py:
      - LoginForm: username, password
    """
    return client.post(
        "/auth/login",
        data={
            "username": username,
            "password": password,
        },
        follow_redirects=False,
    )


def _extract_task_id_from_location(location: str) -> int:
    m = re.search(r"/task/(\d+)$", location)
    assert m, f"Expected redirect Location to end with /task/<id>, got: {location!r}"
    return int(m.group(1))


# --- US-1 (FLASKTODO-3) -----------------------------------------------------


def test_us1_register_redirects_to_login(client, session):
    resp = _register(client, "u1", "pass")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/auth/login")


def test_us1_login_redirects_to_main_index(client, session):
    _register(client, "u1", "pass")

    resp = _login(client, "u1", "pass")
    assert resp.status_code == 302

    # Confirmed by code-step run: Location ends with "/".
    assert resp.headers["Location"].endswith("/")


def test_us1_addtask_requires_login_redirects_to_auth_login(client, session):
    resp = client.get("/addtask", follow_redirects=False)
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_us1_addtask_page_loads_when_authenticated(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    resp = client.get("/addtask")
    assert resp.status_code == 200


# --- US-2 (FLASKTODO-4) -----------------------------------------------------


def test_us2_create_task_redirects_to_task_detail(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    resp = client.post(
        "/addtask",
        data={
            "title": "My Task",
            "desc": "My Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302

    loc = resp.headers["Location"]
    assert "/task/" in loc
    _ = _extract_task_id_from_location(loc)


def test_us2_task_detail_contains_title(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Title To Find",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    resp = client.get(f"/task/{task_id}")
    assert resp.status_code == 200
    assert b"Title To Find" in resp.data


# --- US-3 (FLASKTODO-5) -----------------------------------------------------


def test_us3_edit_task_redirects_and_updates_content(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Old Title",
            "desc": "Old Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    resp = client.post(
        f"/edit/{task_id}",
        data={
            "title": "New Title",
            "desc": "New Desc",
            "deadline": "02.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith(f"/task/{task_id}")

    detail = client.get(f"/task/{task_id}")
    assert detail.status_code == 200
    assert b"New Title" in detail.data


def test_us3_finish_task_redirects_and_sets_finished_true(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Finish Me",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    resp = client.post(f"/finished/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    task = session.get(Task, task_id)
    assert task is not None
    assert task.finished is True


def test_us3_unfinish_task_redirects_and_sets_finished_false(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Unfinish Me",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])
    client.post(f"/finished/{task_id}", follow_redirects=False)

    resp = client.post(f"/unfinished/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith(f"/task/{task_id}")

    task = session.get(Task, task_id)
    assert task is not None
    assert task.finished is False


def test_us3_delete_task_redirects_and_deletes_row(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Delete Me",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    resp = client.post(f"/delete/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    assert session.get(Task, task_id) is None


# --- US-4 (FLASKTODO-6) -----------------------------------------------------


def test_us4_cross_user_task_detail_redirects_to_index(client, session):
    # user A
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Private Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.get("/auth/logout", follow_redirects=False)

    # user B
    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/task/{task_id}", follow_redirects=False)
    assert resp.status_code == 404


def test_us4_cross_user_edit_task_xfail_build_error(client, session):
    # user A creates task
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Private Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.get("/auth/logout", follow_redirects=False)

    # user B attempts to GET /edit/<idA>
    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/edit/{task_id}", follow_redirects=False)
    assert resp.status_code == 404


def test_us4_cross_user_finish_does_not_change_state(client, session):
    # user A
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Private Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.get("/auth/logout", follow_redirects=False)

    # user B
    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.post(f"/finished/{task_id}", follow_redirects=False)
    assert resp.status_code == 404

    task = session.get(Task, task_id)
    assert task is not None
    assert task.finished is False


def test_us4_cross_user_unfinish_returns_404(client, session):
    # Create as user A, then mark finished=True to match AC setup.
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Private Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.post(f"/finished/{task_id}", follow_redirects=False)
    client.get("/auth/logout", follow_redirects=False)

    # user B
    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.post(f"/unfinished/{task_id}", follow_redirects=False)
    assert resp.status_code == 404

    task = session.get(Task, task_id)
    assert task is not None
    assert task.finished is True


def test_us4_cross_user_delete_does_not_delete(client, session):
    # user A
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Private Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.get("/auth/logout", follow_redirects=False)

    # user B
    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.post(f"/delete/{task_id}", follow_redirects=False)
    assert resp.status_code == 404

    assert session.get(Task, task_id) is not None


def test_us4_own_finished_task_edit_redirects_with_flash(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")

    create_resp = client.post(
        "/addtask",
        data={
            "title": "Own Task",
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])

    client.post(f"/finished/{task_id}", follow_redirects=False)

    resp = client.get(f"/edit/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    with client.session_transaction() as sess:
        flashes = sess.get("_flashes", [])
    assert (
        "message",
        "There is no such task or is marked as finished.",
    ) in flashes


# --- GAP-3: state-changing routes are POST-only -----------------------------


def _create_task(client, title="Own Task"):
    create_resp = client.post(
        "/addtask",
        data={
            "title": title,
            "desc": "Desc",
            "deadline": "01.01.2030 12:00",
            "time_offset": "0",
        },
        follow_redirects=False,
    )
    return _extract_task_id_from_location(create_resp.headers["Location"])


def _create_task_with_attachment(client, session, filename="gap3_test.txt"):
    task_id = _create_task(client, "Task With File")
    task = session.get(Task, task_id)
    task.file_path = filename
    task.file_name = filename
    session.commit()
    disk_path = os.path.join(Settings.UPLOAD_FOLDER, str(task.user_id), filename)
    os.makedirs(os.path.dirname(disk_path), exist_ok=True)
    with open(disk_path, "w") as f:
        f.write("gap3 attachment")
    return task_id, disk_path


def _remove_attachment(disk_path):
    if os.path.exists(disk_path):
        os.remove(disk_path)
    for directory in (os.path.dirname(disk_path), Settings.UPLOAD_FOLDER):
        try:
            os.rmdir(directory)
        except OSError:
            pass


def test_gap3_get_finished_returns_405_no_state_change(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id = _create_task(client)

    resp = client.get(f"/finished/{task_id}", follow_redirects=False)
    assert resp.status_code == 405

    task = session.get(Task, task_id)
    assert task.finished is False


def test_gap3_get_unfinished_returns_405_no_state_change(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id = _create_task(client)
    client.post(f"/finished/{task_id}", follow_redirects=False)

    resp = client.get(f"/unfinished/{task_id}", follow_redirects=False)
    assert resp.status_code == 405

    task = session.get(Task, task_id)
    assert task.finished is True


def test_gap3_get_delete_returns_405_no_delete(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id = _create_task(client)

    resp = client.get(f"/delete/{task_id}", follow_redirects=False)
    assert resp.status_code == 405

    assert session.get(Task, task_id) is not None


def test_gap3_get_delete_file_returns_405_no_state_change(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id, disk_path = _create_task_with_attachment(client, session)
    try:
        resp = client.get(f"/delete_file/{task_id}", follow_redirects=False)
        assert resp.status_code == 405

        task = session.get(Task, task_id)
        assert task.file_path == "gap3_test.txt"
        assert task.file_name == "gap3_test.txt"
        assert os.path.exists(disk_path)
    finally:
        _remove_attachment(disk_path)


def test_gap3_cross_user_get_delete_file_returns_405(client, session):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id, disk_path = _create_task_with_attachment(client, session)
    try:
        client.get("/auth/logout", follow_redirects=False)

        _register(client, "userB", "pass")
        _login(client, "userB", "pass")

        resp = client.get(f"/delete_file/{task_id}", follow_redirects=False)
        assert resp.status_code == 405

        task = session.get(Task, task_id)
        assert task.file_path == "gap3_test.txt"
        assert task.file_name == "gap3_test.txt"
        assert os.path.exists(disk_path)
    finally:
        _remove_attachment(disk_path)


def test_gap3_owner_post_delete_file_removes_disk_file_and_clears_fields(
    client, session
):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id, disk_path = _create_task_with_attachment(client, session)
    try:
        resp = client.post(f"/delete_file/{task_id}", follow_redirects=False)
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith(f"/task/{task_id}")

        task = session.get(Task, task_id)
        assert task.file_path is None
        assert task.file_name is None
        assert not os.path.exists(disk_path)
    finally:
        _remove_attachment(disk_path)


def test_gap3_cross_user_post_delete_file_redirects_and_keeps_attachment(
    client, session
):
    _register(client, "userA", "pass")
    _login(client, "userA", "pass")
    task_id, disk_path = _create_task_with_attachment(client, session)
    try:
        client.get("/auth/logout", follow_redirects=False)

        _register(client, "userB", "pass")
        _login(client, "userB", "pass")

        resp = client.post(f"/delete_file/{task_id}", follow_redirects=False)
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/")

        task = session.get(Task, task_id)
        assert task.file_path == "gap3_test.txt"
        assert os.path.exists(disk_path)
    finally:
        _remove_attachment(disk_path)


def test_gap3_index_done_is_post_form(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")
    client.post(
        "/addtask",
        data={"title": "T", "desc": "D", "deadline": "01.01.2030 12:00", "time_offset": "0"},
        follow_redirects=False,
    )
    resp = client.get("/")
    assert resp.status_code == 200
    assert b'<form method="post"' in resp.data
    assert b'action="/finished/' in resp.data
    assert b'href="/finished/' not in resp.data


def test_gap3_task_page_actions_are_post_forms(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")
    create_resp = client.post(
        "/addtask",
        data={"title": "T", "desc": "D", "deadline": "01.01.2030 12:00", "time_offset": "0"},
        follow_redirects=False,
    )
    task_id = _extract_task_id_from_location(create_resp.headers["Location"])
    resp = client.get(f"/task/{task_id}")
    assert resp.status_code == 200
    for path in (f"/finished/{task_id}", f"/delete/{task_id}"):
        assert f'action="{path}"'.encode() in resp.data
        assert f'href="{path}"'.encode() not in resp.data
