"""Shadow DOM.

A web component can hide its inner structure in a shadow root, a sealed box inside the page.
Ordinary page scripts and selectors don’t see inside it.
This page has a custom element, <my-paragraph>, with its own hidden inside.

The file’s point: Playwright can reach into open shadow roots with plain CSS or text locators, which in Selenium takes extra steps.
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

    assert page.locator("my-paragraph slot").count() >= 1  # CSS reaches into the open shadow root
    assert page.locator("xpath=//my-paragraph//slot").count() == 0  # XPath cannot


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
