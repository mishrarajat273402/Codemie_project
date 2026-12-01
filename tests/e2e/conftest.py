import os
import time
from dataclasses import dataclass
from typing import Optional, Dict
from urllib.parse import urljoin

import pytest
from playwright.sync_api import Page


# ============================================================
# Pytest target version note (human environment vs repo pin)
# ============================================================
# Target pytest 8.4.2 (from the human's venv).
# requirements.txt pins pytest==6.2.5; discrepancy flagged, not resolved.
#
# This conftest includes a pytest_runtest_makereport hookwrapper intended
# for pytest 8.4.2 and is NOT YET RUN.


# ----------------------------
# Setup failure classification
# ----------------------------


@dataclass
class SetupError(Exception):
    """Raised when test preconditions fail (e.g., cannot register/login/create task).

    These failures should be treated as setup failures, not AC failures.
    """

    message: str

    def __str__(self) -> str:
        return self.message


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Annotate SetupError failures as SETUP FAILED via report sections.

    Intended for pytest 8.4.2 (human's venv). Not yet run.

    Implementation approach:
    - hookwrapper=True with yield
    - outcome.get_result() to retrieve TestReport
    - call.excinfo.errisinstance(SetupError)
    - rep.sections.append(("SETUP FAILED", "...")) to add a labeled section

    Note: Rendering in pytest-html is unverified until a run is performed.
    """

    outcome = yield
    rep = outcome.get_result()

    # Only annotate the test-call phase
    if rep.when != "call":
        return

    if call.excinfo is not None and call.excinfo.errisinstance(SetupError):
        rep.sections.append(("SETUP FAILED", str(call.excinfo.value)))


# ----------------------------
# Env + URL helpers
# ----------------------------


def _env(name: str, default: Optional[str] = None) -> str:
    val = os.getenv(name, default)
    if not val:
        raise RuntimeError(f"Missing required env var: {name}")
    return val


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.getenv("BASE_URL", "http://127.0.0.1:5000").rstrip("/") + "/"


@pytest.fixture(scope="session")
def url(base_url):
    def _u(path: str) -> str:
        return urljoin(base_url, path.lstrip("/"))

    return _u


@pytest.fixture(scope="session")
def creds_template_user1() -> Dict[str, str]:
    return {
        "username": _env("E2E_USER1_USERNAME"),
        "password": _env("E2E_USER1_PASSWORD"),
    }


@pytest.fixture(scope="session")
def creds_template_user2() -> Dict[str, str]:
    return {
        "username": _env("E2E_USER2_USERNAME"),
        "password": _env("E2E_USER2_PASSWORD"),
    }


@pytest.fixture()
def unique_creds(creds_template_user1, creds_template_user2) -> Dict[str, Dict[str, str]]:
    # Dotted suffix usernames allowed (human-confirmed: only DataRequired + uniqueness).
    suffix = str(int(time.time() * 1000))
    return {
        "userA": {
            "username": f"{creds_template_user1['username']}.{suffix}",
            "password": creds_template_user1["password"],
        },
        "userB": {
            "username": f"{creds_template_user2['username']}.{suffix}",
            "password": creds_template_user2["password"],
        },
    }


# ----------------------------
# Verified selectors (human HTML)
# ----------------------------

# Login page
LOGIN_USERNAME = "#username"
LOGIN_PASSWORD = "#password"
LOGIN_SUBMIT = "#submit"

# Register page
REGISTER_USERNAME = "#username"
REGISTER_PASSWORD = "#password"
REGISTER_PASSWORD2 = "#password2"
REGISTER_SUBMIT = "#submit"

# Add task page
ADD_TITLE = "#title"
ADD_DESC = "textarea#desc"
ADD_DEADLINE = "#deadline"
ADD_SUBMIT = "#submit"
ADD_TIME_OFFSET = "#time_offset"  # hidden; value "-330" per human HTML; do not fill

# Flash selector:
# Verified on login/register pages only (human paste).
# Unverified on index page and 404.html (human note).
FLASH_SELECTOR = "div.alert[role='alert']"


@pytest.fixture()
def register_user(page: Page, url):
    def _register(username: str, password: str) -> None:
        page.goto(url("/auth/register"))
        page.locator(REGISTER_USERNAME).fill(username)
        page.locator(REGISTER_PASSWORD).fill(password)
        page.locator(REGISTER_PASSWORD2).fill(password)
        page.locator(REGISTER_SUBMIT).click()

        # Setup validation: if still on register page, treat as setup failure.
        if page.url.endswith("/auth/register"):
            flash = page.locator(FLASH_SELECTOR)
            msg = flash.first.inner_text() if flash.count() else "(no flash found)"
            raise SetupError(
                f"Registration did not complete for user={username}. URL={page.url}. Flash={msg}"
            )

    return _register


@pytest.fixture()
def login(page: Page, url):
    def _login(username: str, password: str) -> None:
        page.goto(url("/auth/login"))
        page.locator(LOGIN_USERNAME).fill(username)
        page.locator(LOGIN_PASSWORD).fill(password)
        page.locator(LOGIN_SUBMIT).click()

        # Setup validation: if still on login page, treat as setup failure.
        if page.url.endswith("/auth/login"):
            flash = page.locator(FLASH_SELECTOR)
            msg = flash.first.inner_text() if flash.count() else "(no flash found)"
            raise SetupError(
                f"Login did not complete for user={username}. URL={page.url}. Flash={msg}"
            )

    return _login


@pytest.fixture()
def create_task(page: Page, url):
    def _create_task(title: str) -> int:
        page.goto(url("/addtask"))
        page.locator(ADD_TITLE).fill(title)
        page.locator(ADD_DESC).fill("desc")
        page.locator(ADD_DEADLINE).fill("01.01.2030 12:00")

        # Do not fill time_offset; rely on page-provided hidden value "-330".
        page.locator(ADD_SUBMIT).click()

        # Setup validation: must land on /task/<id>
        if "/task/" not in page.url:
            raise SetupError(
                f"Task creation did not navigate to /task/<id>. URL={page.url}"
            )

        task_id_str = page.url.rstrip("/").split("/task/")[-1]
        try:
            return int(task_id_str)
        except ValueError as e:
            raise SetupError(f"Could not parse task id from URL={page.url}") from e

    return _create_task
