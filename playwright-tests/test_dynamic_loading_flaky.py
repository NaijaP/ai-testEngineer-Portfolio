"""DELIBERATELY FAILING - feeds the failure-triage agent.

This file is part of the portfolio's end-to-end demo, not an accident. It produces a
genuine Playwright timeout in `results.xml` so that
`ai-agents/flaky_test_triage_agent` has a real environment/timing failure to triage,
and should be classified SAFE_TO_RETRY.

The race is real, not simulated: /dynamic_loading/1 reveals #finish after ~5s, and
the assertion only allows 1.5s - the same shape as a test tuned on a fast laptop and
then run on a slow CI runner. The resulting message
("Timeout 1500ms exceeded ... waiting for locator") is what the agent matches
against its known-flaky signatures.

Deselect it with:  pytest -m "not triage_demo"
"""
import pytest
from playwright.sync_api import Page, expect

BASE = "https://the-internet.herokuapp.com"


@pytest.mark.ui
@pytest.mark.triage_demo
def test_dynamic_loading_finishes_in_time(page: Page):
    page.goto(f"{BASE}/dynamic_loading/1")
    page.get_by_role("button", name="Start").click()

    # Too short on purpose: the element needs ~5s, this waits 1.5s.
    expect(page.locator("#finish")).to_be_visible(timeout=1500)
    expect(page.locator("#finish")).to_have_text("Hello World!")


@pytest.mark.ui
def test_dynamic_loading_passes_with_a_sane_timeout(page: Page):
    """Control case - proves the page works and the only defect above is the budget."""
    page.goto(f"{BASE}/dynamic_loading/1")
    page.get_by_role("button", name="Start").click()

    expect(page.locator("#finish")).to_have_text("Hello World!", timeout=15000)
