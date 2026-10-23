"""Multiple tabs, windows and browser contexts.

Interview point: distinguish the three.
  * expect_popup()  - a new tab the *site* opened; you must register the waiter
                      before the click, or the event is already gone.
  * context.new_page() - a tab *you* opened; shares cookies/storage with its siblings.
  * browser.new_context() - a whole separate session, which is how you test two
                      logged-in users in one test without logging out.
"""
import pytest
from playwright.sync_api import Browser, Page, expect


@pytest.mark.ui
def test_site_opened_popup(page: Page):
    page.goto("https://the-internet.herokuapp.com/windows")

    # The waiter has to be armed first - hence the `with` block around the click.
    with page.expect_popup() as popup_info:
        page.get_by_role("link", name="Click Here").click()
    new_tab = popup_info.value

    expect(new_tab.locator("h3")).to_have_text("New Window")
    # The original page is untouched and still usable.
    expect(page.locator("h3")).to_have_text("Opening a new window")

    new_tab.close()
    expect(page.locator("h3")).to_have_text("Opening a new window")


@pytest.mark.ui
def test_pages_in_one_context_share_session(page: Page):
    context = page.context
    page.goto("https://the-internet.herokuapp.com/login")
    page.locator("#username").fill("tomsmith")
    page.locator("#password").fill("SuperSecretPassword!")
    page.get_by_role("button", name="Login").click()
    expect(page.locator("#flash")).to_contain_text("You logged into a secure area!")

    # Same context -> same cookie jar -> the second tab is already authenticated.
    second_tab = context.new_page()
    second_tab.goto("https://the-internet.herokuapp.com/secure")
    expect(second_tab.locator("h2")).to_have_text("Secure Area")
    second_tab.close()


@pytest.mark.ui
def test_separate_contexts_are_isolated(browser: Browser):
    logged_in = browser.new_context()
    anonymous = browser.new_context()
    try:
        page_a = logged_in.new_page()
        page_a.goto("https://the-internet.herokuapp.com/login")
        page_a.locator("#username").fill("tomsmith")
        page_a.locator("#password").fill("SuperSecretPassword!")
        page_a.get_by_role("button", name="Login").click()
        expect(page_a.locator("h2")).to_have_text("Secure Area")

        # Different context -> no cookies -> bounced back to /login.
        page_b = anonymous.new_page()
        page_b.goto("https://the-internet.herokuapp.com/secure")
        expect(page_b.locator("#flash")).to_contain_text("You must login to view the secure area!")
    finally:
        logged_in.close()
        anonymous.close()
