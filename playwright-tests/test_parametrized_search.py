"""Data-driven tests and parallel execution.

Interview point: @pytest.mark.parametrize is pytest's DataProvider. Three things
worth saying out loud -
  * load the data from a file, not from a literal, so non-coders can extend the matrix
  * give each row a readable `id`, or the report shows login_cases0..4 and a failure
    tells you nothing
  * each row is a separate test item, which is what makes `pytest -n auto`
    (pytest-xdist) able to spread them across processes. Rows must therefore not
    depend on each other or share mutable state.

Run in parallel with:  pytest test_parametrized_search.py -n auto
"""
import json
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

BASE = "https://the-internet.herokuapp.com"

LOGIN_CASES = json.loads((Path(__file__).parent / "data" / "login_cases.json").read_text())["login_cases"]


@pytest.mark.ui
@pytest.mark.parametrize("case", LOGIN_CASES, ids=[c["id"] for c in LOGIN_CASES])
def test_login_matrix(page: Page, case):
    page.goto(f"{BASE}/login")
    page.locator("#username").fill(case["username"])
    page.locator("#password").fill(case["password"])
    page.get_by_role("button", name="Login").click()

    expect(page.locator("#flash")).to_contain_text(case["expected_message"])


@pytest.mark.ui
@pytest.mark.parametrize(
    "path,heading",
    [
        ("/checkboxes", "Checkboxes"),
        ("/dropdown", "Dropdown List"),
        ("/hovers", "Hovers"),
        ("/inputs", "Inputs"),
        ("/tables", "Data Tables"),
    ],
)
def test_pages_render_expected_heading(page: Page, path, heading):
    """Cheap breadth check - the kind of row set that benefits most from -n auto."""
    page.goto(f"{BASE}{path}")
    expect(page.locator("h3")).to_have_text(heading)


@pytest.mark.ui
@pytest.mark.parametrize("option_label", ["Option 1", "Option 2"])
def test_dropdown_selection(page: Page, option_label):
    page.goto(f"{BASE}/dropdown")
    dropdown = page.locator("#dropdown")

    dropdown.select_option(label=option_label)
    expect(dropdown).to_have_value("1" if option_label == "Option 1" else "2")


@pytest.mark.ui
@pytest.mark.parametrize("row_index", range(3))
def test_each_table_row_has_a_due_amount(page: Page, row_index):
    """Stacked parametrize over data discovered at runtime, one assertion per row."""
    page.goto(f"{BASE}/tables")
    due_cell = page.locator("#table1 tbody tr").nth(row_index).locator("td").nth(3)

    expect(due_cell).to_contain_text("$")
