"""Deliberate failure for the self-healing step: outdated locator.

The test looks for a button called "Sign in", but the page calls it "Login".
Retrying never helps, but a corrected locator would make the test pass.
"""
import pytest
from playwright.sync_api import Page, expect

from utils.credentials import saucedemo_user


@pytest.mark.ui
@pytest.mark.triage_demo
@pytest.mark.self_healing
def test_saucedemo_login_with_outdated_locator(page: Page):
    user = saucedemo_user()
    page.goto("https://www.saucedemo.com")
    page.get_by_placeholder("Username").fill(user["username"])
    page.get_by_placeholder("Password").fill(user["password"])

    # outdated locator: the button is now called "Login"
    page.get_by_role("button", name="Sign in").click(timeout=5000)

    expect(page.get_by_text("Products")).to_be_visible()