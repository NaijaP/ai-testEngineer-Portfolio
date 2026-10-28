"""Deliberate failure for the triage agent: wrong password.

The login is rejected, so the page never reaches the dashboard and the next step times out.
In the log this looks like a slow page (a timeout), but it fails on every run, so a retry
cannot fix it.
"""
import pytest
from playwright.sync_api import Page
from utils.credentials import invalid_user



@pytest.mark.ui
@pytest.mark.triage_demo
def test_orders_button_after_wrong_password(page: Page):
    user = invalid_user()
    page.goto("https://rahulshettyacademy.com/client")
    page.get_by_placeholder("email@example.com").fill(user["userEmail"])
    page.get_by_placeholder("enter your passsword").fill(user["userPassword"])
    page.get_by_role("button", name="Login").click()

    # The login was rejected, so this button never appears
    page.get_by_role("button", name="ORDERS").click(timeout=5000)