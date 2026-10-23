"""Auto-wait / web-first assertions vs manual waits.

Interview point: expect() retries the assertion until it passes or times out, so
sleep() and wait_for_selector() are almost never needed. The same check is written
three ways below - only the first one is the recommended style.
"""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.ui
def test_web_first_assertion_auto_waits(page: Page):
    page.goto("https://the-internet.herokuapp.com/dynamic_loading/2")
    page.get_by_role("button", name="Start").click()

    # #finish is only rendered after ~5s. expect() polls, so no explicit wait needed.
    # The per-assertion timeout overrides the global one just for this check.
    expect(page.locator("#finish")).to_have_text("Hello World!", timeout=15000)


@pytest.mark.ui
def test_manual_wait_for_selector(page: Page):
    page.goto("https://the-internet.herokuapp.com/dynamic_loading/2")
    page.get_by_role("button", name="Start").click()

    # Older style - works, but you own the waiting and get a worse failure message.
    page.wait_for_selector("#finish", state="visible", timeout=15000)
    assert page.locator("#finish").inner_text() == "Hello World!"


@pytest.mark.ui
def test_assertion_variants(page: Page):
    page.goto("https://the-internet.herokuapp.com/checkboxes")
    checkboxes = page.locator("input[type='checkbox']")

    expect(checkboxes).to_have_count(2)
    expect(checkboxes.nth(0)).not_to_be_checked()
    expect(checkboxes.nth(1)).to_be_checked()

    checkboxes.nth(0).check()
    expect(checkboxes.nth(0)).to_be_checked()

    # negative assertion also retries - it waits for the element to *stop* matching
    expect(page.locator("#does-not-exist")).to_have_count(0)


@pytest.mark.ui
def test_locator_is_lazy_not_a_snapshot(page: Page):
    page.goto("https://the-internet.herokuapp.com/add_remove_elements/")
    delete_buttons = page.locator("button.added-manually")

    # The locator is re-resolved on every use, so the same object reflects new DOM.
    expect(delete_buttons).to_have_count(0)
    for _ in range(3):
        page.get_by_role("button", name="Add Element").click()
    expect(delete_buttons).to_have_count(3)

    delete_buttons.first.click()
    expect(delete_buttons).to_have_count(2)
