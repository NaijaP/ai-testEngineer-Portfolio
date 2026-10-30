# AI Test Engineer Portfolio

[![Playwright tests](https://github.com/NaijaP/ai-testEngineer-Portfolio/actions/workflows/playwright-tests.yml/badge.svg?branch=main)](https://github.com/NaijaP/ai-testEngineer-Portfolio/actions/workflows/playwright-tests.yml)

Python + Playwright + pytest test automation, plus AI agents that triage test failures and propose fixes for broken locators.

- `playwright-tests/` - UI, API, network-mocking and BDD tests ([structure](playwright-tests/PROJECT_STRUCTURE.md))
- `ai-agents/` - flaky-test triage agent, self-healing locator step, and a Kubernetes runbook RAG agent (Gemini + LangGraph + FAISS)
- `scripts/run_regression_triage.py` - runs the suite, triages failures, retries the safe ones, tries to heal broken locators, gives a final decision

## What is tested

| Area | Folder | Site |
|---|---|---|
| UI (iframes, dialogs, shadow DOM, keyboard, drag and drop, uploads) | `tests/ui` | the-internet.herokuapp.com, rahulshettyacademy.com |
| Negative login (wrong password, empty fields) | `tests/ui/test_login_negative.py` | rahulshettyacademy.com |
| API (auth, products, pagination, search, cart, 404s) | `tests/api` | dummyjson.com |
| Network mocking and interception | `tests/network` | rahulshettyacademy.com |
| End to end: API creates data, UI verifies (incl. BDD) | `tests/e2e` | rahulshettyacademy.com |
| Checkout flow drafted with Playwright MCP, then reviewed | `tests/playwright_mcp` | saucedemo.com |
| Tests that fail on purpose (input for the AI agents) | `tests/triage_demo` | several |

Patterns used: Page Object Model, fixtures, parametrization, markers (`ui`, `api`, `smoke`, `triage_demo`, `self_healing`, `mcp_generated`), JSON test data, pytest-bdd.

## Setup

Needs Python 3.12 or newer.

**Windows (PowerShell)**
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r playwright-tests\requirements.txt
playwright install
```

**Mac / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r playwright-tests/requirements.txt
playwright install
```

## Run the tests

Run from the `playwright-tests` folder:

```
cd playwright-tests
pytest                      # everything (opens a visible browser, see pytest.ini)
pytest tests/api -v         # API tests only
pytest -m ui                # UI tests only
pytest -m "not triage_demo" # skip the tests that fail on purpose
pytest -o addopts=""        # headless, without --headed / --slowmo
```

`tests/triage_demo` fails on purpose. It is input for the AI agents below.

## AI triage and self-healing (optional)

Needs a free Google AI Studio key.

**Windows**
```powershell
py -m venv ai-agents\.venv
ai-agents\.venv\Scripts\python -m pip install -r ai-agents\requirements.txt
```
**Mac / Linux**
```bash
python3 -m venv ai-agents/.venv
ai-agents/.venv/bin/python -m pip install -r ai-agents/requirements.txt
```

Create `ai-agents/.env` (it is git-ignored):
```
GOOGLE_API_KEY=your-key-here
```

Run the whole flow from the repo root (Windows: `py`, Mac: `python3`). The demo tests are the ones that show every outcome:
```
py scripts\run_regression_triage.py -m triage_demo
py scripts\run_regression_triage.py -m "not triage_demo"   # a normal regression
```

What happens:
1. Playwright runs and writes `reports/results.xml`. A pytest hook also saves a page outline of every failed test into it.
2. If tests fail, the triage agent (LangGraph + RAG over known failure patterns) labels each one `SAFE_TO_RETRY` or `NEEDS_HUMAN_REVIEW`.
3. Only the safe ones are re-run once. A pass is **flaky**; a second failure goes to human review.
4. Whatever still fails goes to the self-healing step:
   - only "waiting for ..." timeouts are considered, with no LLM call for the rest;
   - failures are grouped by the broken locator, so one LLM call serves all of them;
   - the LLM proposes one new locator from the failing line and the page outline;
   - code checks it is an allowed locator shape and exists on the page;
   - the test is run once with the new locator. Only a pass counts.
5. Final decision: **flaky**, **locator fix found** (a human applies it; nothing edits the test files), or **needs human review**.

![Triage result on the GitHub run summary](docs/triage-summary.png)

*Demo run on the four tests that fail on purpose (`-m triage_demo`): the agent separates a flaky-looking timing test, a verified locator fix, and two real failures that need a human.*

The per-test details from the same kind of run (the agent's wording changes a little between runs):

| Result | Test | Why |
|---|---|---|
| 🛠️ Locator fix | `test_saucedemo_login_with_outdated_locator` | Passes with `page.get_by_role("button", name="Login")`. A human applies it. |
| 🟠 Failed again | `test_dynamic_loading_finishes_in_time` | Agent called it safe to retry, but it failed again. Short assertion timeout (1500ms) on a slow CI runner; the element exists but wasn't visible yet. |
| 🔴 Needs review | `test_orders_button_after_wrong_password` | Agent: Action timeout waiting for ORDERS button; likely a real failure due to wrong password prevention. |
| 🔴 Needs review | `test_outstanding_balance_matches_expected_total` | Agent: Deterministic value mismatch assertion comparing expected vs actual totals ($325.00 vs $251.00). |

## Playwright MCP

`tests/playwright_mcp/` holds tests that were drafted with [Playwright MCP](https://github.com/microsoft/playwright-mcp)
(an AI assistant exploring the real site through a browser), then reviewed and edited by hand.
They are ordinary pytest tests and do not need MCP to run.

Setup used (Claude Code): `claude mcp add playwright -- npx @playwright/mcp@latest`