"""JS dialogs: alert, confirm, prompt.

Interview point: Playwright auto-dismisses dialogs unless a handler is registered,
so a test that forgets the handler sees the "cancelled" branch and often passes for
the wrong reason. Register page.on("dialog", ...) *before* the click, and use
once() rather than on() when a page raises several dialogs in one test.
"""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.ui
def test_alert_accept_and_read_message(page: Page):
    page.goto("https://the-internet.herokuapp.com/javascript_alerts")

    seen = []

    def handle(dialog):
        seen.append((dialog.type, dialog.message))
        dialog.accept()

    page.once("dialog", handle)
    page.get_by_role("button", name="Click for JS Alert").click()

    assert seen == [("alert", "I am a JS Alert")]
    expect(page.locator("#result")).to_have_text("You successfully clicked an alert")


@pytest.mark.ui
def test_confirm_dismiss(page: Page):
    page.goto("https://the-internet.herokuapp.com/javascript_alerts")

    page.once("dialog", lambda dialog: dialog.dismiss())
    page.get_by_role("button", name="Click for JS Confirm").click()

    expect(page.locator("#result")).to_have_text("You clicked: Cancel")


@pytest.mark.ui
def test_confirm_accept(page: Page):
    page.goto("https://the-internet.herokuapp.com/javascript_alerts")

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Click for JS Confirm").click()

    expect(page.locator("#result")).to_have_text("You clicked: Ok")


@pytest.mark.ui
def test_prompt_with_typed_text(page: Page):
    page.goto("https://the-internet.herokuapp.com/javascript_alerts")

    page.once("dialog", lambda dialog: dialog.accept("playwright"))
    page.get_by_role("button", name="Click for JS Prompt").click()

    expect(page.locator("#result")).to_have_text("You entered: playwright")


@pytest.mark.ui
def test_unhandled_dialog_is_auto_dismissed(page: Page):
    """Documents the default, which is the usual cause of a confusing false pass."""
    page.goto("https://the-internet.herokuapp.com/javascript_alerts")

    page.get_by_role("button", name="Click for JS Prompt").click()
    expect(page.locator("#result")).to_have_text("You entered: null")
