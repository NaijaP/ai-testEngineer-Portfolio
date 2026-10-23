"""Shadow DOM.

Interview point: Playwright locators pierce *open* shadow roots automatically, so
the Selenium ritual of walking .shadow_root level by level is unnecessary. Two
things still do not pierce: CSS that crosses the boundary explicitly (there is no
need for it) and XPath, which cannot see into a shadow root at all. Closed shadow
roots need page.evaluate().
"""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.ui
def test_locator_pierces_open_shadow_root(page: Page):
    page.goto("https://the-internet.herokuapp.com/shadowdom")

    # <my-paragraph> is a custom element; these <li>s are slotted into its shadow root.
    items = page.locator("my-paragraph ul li")
    expect(items).to_have_count(2)
    expect(items.first).to_have_text("Let's have some different text!")
    expect(items.nth(1)).to_have_text("In a list!")


@pytest.mark.ui
def test_text_engine_also_pierces(page: Page):
    page.goto("https://the-internet.herokuapp.com/shadowdom")
    expect(page.get_by_text("In a list!")).to_be_visible()


@pytest.mark.ui
def test_xpath_cannot_see_into_shadow_dom(page: Page):
    """The failure mode worth knowing: the same element is findable by CSS, not XPath."""
    page.goto("https://the-internet.herokuapp.com/shadowdom")

    assert page.locator("my-paragraph ul li").count() == 2
    assert page.locator("xpath=//my-paragraph//ul/li").count() == 0


@pytest.mark.ui
def test_reach_shadow_root_via_evaluate(page: Page):
    """Escape hatch for closed shadow roots, where locators genuinely cannot help."""
    page.goto("https://the-internet.herokuapp.com/shadowdom")

    slot_names = page.evaluate(
        """() => Array.from(
            document.querySelector('my-paragraph').shadowRoot.querySelectorAll('slot')
        ).map(s => s.name)"""
    )
    assert "my-text" in slot_names
