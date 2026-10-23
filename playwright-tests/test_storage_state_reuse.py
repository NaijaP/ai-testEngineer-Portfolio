"""Auth reuse via storage_state - log in once per session, not once per test.

Interview point: this is the standard answer to "how do you stop paying the login
cost in every test?". Log in once, dump cookies + localStorage with
context.storage_state(), and hand that file to every later new_context(). It also
keeps tests independent, because each context still gets its own browser state.

test_Network2.py uses add_init_script() to seed a localStorage token, which is the
other technique - useful when you can mint a token out of band and want to skip the
login UI entirely. storage_state is the one to reach for when login must be real.
"""
import json
from pathlib import Path

import pytest
from playwright.sync_api import Browser, expect

BASE = "https://the-internet.herokuapp.com"


@pytest.fixture(scope="session")
def auth_state(browser: Browser, tmp_path_factory) -> Path:
    """Logs in exactly once for the whole session and returns the state file."""
    state_file = tmp_path_factory.mktemp("auth") / "state.json"
    context = browser.new_context()
    page = context.new_page()

    page.goto(f"{BASE}/login")
    page.locator("#username").fill("tomsmith")
    page.locator("#password").fill("SuperSecretPassword!")
    page.get_by_role("button", name="Login").click()
    expect(page.locator("#flash")).to_contain_text("You logged into a secure area!")

    context.storage_state(path=state_file)
    context.close()
    return state_file


@pytest.mark.ui
def test_state_file_captured_the_session_cookie(auth_state: Path):
    state = json.loads(auth_state.read_text())
    assert state["cookies"], "no cookies captured - login probably did not happen"
    assert any(c["domain"].endswith("herokuapp.com") for c in state["cookies"])


@pytest.mark.ui
def test_reuse_state_skips_the_login_form(browser: Browser, auth_state: Path):
    context = browser.new_context(storage_state=auth_state)
    try:
        page = context.new_page()
        page.goto(f"{BASE}/secure")          # straight to the protected page
        expect(page.locator("h2")).to_have_text("Secure Area")
    finally:
        context.close()


@pytest.mark.ui
def test_second_context_reuses_the_same_state(browser: Browser, auth_state: Path):
    """Shows the win: N tests, one login. This one never touches /login either."""
    context = browser.new_context(storage_state=auth_state)
    try:
        page = context.new_page()
        page.goto(f"{BASE}/secure")
        expect(page.get_by_role("link", name="Logout")).to_be_visible()
    finally:
        context.close()


@pytest.mark.ui
def test_fresh_context_is_still_anonymous(browser: Browser, auth_state: Path):
    """The state is opt-in, so isolation is not lost by introducing the fixture."""
    context = browser.new_context()
    try:
        page = context.new_page()
        page.goto(f"{BASE}/secure")
        expect(page.locator("#flash")).to_contain_text("You must login to view the secure area!")
    finally:
        context.close()
