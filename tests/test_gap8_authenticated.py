import re

import pytest
from werkzeug.routing import BuildError

from app.models import Task


# GAP-8: Authenticated end-to-end tests for task flows and authorization.
# Tests are written with the Flask test client (no browser automation).


def _register(client, username: str, password: str):
    """Register a user via POST /auth/register.

    Field names are verified in app/auth/forms.py:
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

    Field names are verified in app/auth/forms.py:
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

    # Per approved process: Code step must observe whether this ends with '/' or '/index'
    # and report it. To avoid hard-coding behavior that may vary between '/' and '/index',
    # allow either.
    loc = resp.headers["Location"]
    assert loc.endswith("/") or loc.endswith("/index"), f"Unexpected login redirect Location: {loc!r}"


def test_us1_addtask_requires_login_redirects_to_auth_login(client, session):
    resp = client.get("/addtask", follow_redirects=False)
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_us1_addtask_page_loads_when_authenticated(client, session):
    _register(client, "u1", "pass")
    _login(client, "u1", "pass")

    resp = client.get("/addtask")
    assert resp.status_code == 200
    # Minimal assertion: page is rendered (story does not mandate exact HTML text)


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
    task_id = _extract_task_id_from_location(loc)
    assert isinstance(task_id, int)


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

    resp = client.get(f"/finished/{task_id}", follow_redirects=False)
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
    client.get(f"/finished/{task_id}", follow_redirects=False)

    resp = client.get(f"/unfinished/{task_id}", follow_redirects=False)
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

    resp = client.get(f"/delete/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    assert session.get(Task, task_id) is None


# --- US-4 (FLASKTODO-6) -----------------------------------------------------


def test_us4_cross_user_task_detail_redirects_to_index(client, session):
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

    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/task/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


@pytest.mark.xfail(
    strict=True,
    raises=BuildError,
    reason=(
        "Known defect (GAP-13): edit_task uses url_for('index') (app/main/routes.py L84). "
        "Cause 'url_for(\"index\") has no matching endpoint' is not yet confirmed by a test run."
    ),
)
def test_us4_cross_user_edit_task_xfail_build_error(client, session):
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

    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    client.get(f"/edit/{task_id}", follow_redirects=False)


def test_us4_cross_user_finish_does_not_change_state(client, session):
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

    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/finished/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    task = session.get(Task, task_id)
    assert task is not None
    assert task.finished is False


def test_us4_cross_user_unfinish_redirects_to_index(client, session):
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

    client.get(f"/finished/{task_id}", follow_redirects=False)
    client.get("/auth/logout", follow_redirects=False)

    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/unfinished/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


def test_us4_cross_user_delete_does_not_delete(client, session):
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

    _register(client, "userB", "pass")
    _login(client, "userB", "pass")

    resp = client.get(f"/delete/{task_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    assert session.get(Task, task_id) is not None