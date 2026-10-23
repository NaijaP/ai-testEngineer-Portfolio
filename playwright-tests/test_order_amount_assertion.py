"""DELIBERATELY FAILING - feeds the failure-triage agent.

The counterpart to test_dynamic_loading_flaky.py. That one fails on timing; this one
fails on *data*, by asserting a billing total that does not match what the
application reports. It should be classified NEEDS_HUMAN_REVIEW: retrying it will
never make it pass, because either the expectation or the application is wrong, and
only a person can say which.

Having both in one `results.xml` is what makes the triage agent's verdict meaningful
- an agent that labels everything SAFE_TO_RETRY would score well on a run containing
only flakes.

Deselect it with:  pytest -m "not triage_demo"
"""
import pytest
from playwright.sync_api import Page, expect

BASE = "https://the-internet.herokuapp.com"

# Deliberately wrong: the real outstanding balance on /tables is not this.
EXPECTED_ORDER_TOTAL = 325.00


def _due_amounts(page: Page) -> list:
    cells = page.locator("#table1 tbody tr td:nth-child(4)")
    return [float(text.replace("$", "").strip()) for text in cells.all_text_contents()]


@pytest.mark.ui
@pytest.mark.triage_demo
def test_outstanding_balance_matches_expected_total(page: Page):
    page.goto(f"{BASE}/tables")
    expect(page.locator("#table1 tbody tr")).to_have_count(4)

    amounts = _due_amounts(page)
    actual_total = round(sum(amounts), 2)

    assert actual_total == EXPECTED_ORDER_TOTAL, (
        f"Order total mismatch: expected ${EXPECTED_ORDER_TOTAL:.2f} "
        f"but the application reported ${actual_total:.2f} "
        f"from line items {amounts}. Billing data or expectation is wrong."
    )


@pytest.mark.ui
def test_every_line_item_is_a_positive_amount(page: Page):
    """Control case - the table itself is fine, so the failure above is about the number."""
    page.goto(f"{BASE}/tables")

    amounts = _due_amounts(page)
    assert len(amounts) == 4
    assert all(amount > 0 for amount in amounts)
