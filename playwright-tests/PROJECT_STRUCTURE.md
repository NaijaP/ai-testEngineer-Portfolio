# Project Structure

Python + Playwright + pytest test automation framework for
[rahulshettyacademy.com](https://rahulshettyacademy.com/client) (e-commerce app with a REST API)
and [the-internet.herokuapp.com](https://the-internet.herokuapp.com) (UI practice cases).

## Folder layout

```
playwright-tests/
├── conftest.py              Shared fixtures and command-line options
├── pytest.ini               pytest settings (headed mode, slow-mo, markers)
├── requirements.txt         Python dependencies
│
├── pageObjects/             Page Object Model - one class per page
│   ├── login.py             LoginPage: open the app, log in -> DashboardPage
│   ├── dashboard.py         DashboardPage: open orders -> OrdersHistoryPage
│   ├── ordersHistory.py     OrdersHistoryPage: open an order by id -> OrderDetailsPage
│   └── orderDetails.py      OrderDetailsPage: verify the "Thank you" message
│
├── utils/                   API helpers used to create test data
│   ├── apiBase.py           Login + create order (fixed test user)
│   └── apiBaseFramework.py  Same, with the user passed in (used by the framework tests)
│
├── data/                    Test data as JSON
│   ├── credentials.json     Users for the e-commerce app
│   └── login_cases.json     Login scenarios for the data-driven test
│
├── features/                BDD feature files (Gherkin)
│   └── orderTransaction.feature
│
├── assets/                  Files used by the upload tests
│   └── upload_sample.txt
│
└── test_*.py                Test files (see below)
```

## Test files

| File | What it covers |
|---|---|
| `tests/e2e/test_framework_web_api.py` | End-to-end: create an order via API, verify it in the UI using page objects; data-driven from `credentials.json` |
| `tests/e2e/test_web_api.py` | Same flow written without page objects |
| `tests/e2e/test_pytest-bddTest.py` | BDD step definitions for `orderTransaction.feature` |
| `tests/network/test_Network1.py` | Mock the orders API response (`route.fulfill`) |
| `tests/network/test_Network2.py` | Modify a request (`route.continue_`) and inject a login token into localStorage |
| `tests/network/test_network_mocking.py` | Mock, modify, block and observe network traffic |
| `tests/ui/test_storage_state_reuse.py` | Log in once and reuse the session with `storage_state` |
| `tests/ui/test_data_driven_parameterized.py` | Data-driven tests with `@pytest.mark.parametrize` |
| `tests/ui/test_playwrightBasics.py` | Browser launch, core locators, Firefox |
| `tests/ui/test_UIValidations_1.py` | Add items to cart, child window handling |
| `tests/ui/test_MoreValidations.py` | Hide/show, dialogs, hover, iframes, web tables |
| `tests/ui/test_web_first_assertions.py` | Auto-waiting `expect()` vs manual waits |
| `tests/ui/test_iframes.py` | iframes and nested frames |
| `tests/ui/test_shadow_dom.py` | Shadow DOM locators |
| `tests/ui/test_js_dialogs.py` | alert, confirm, prompt |
| `tests/ui/test_multiple_tabs.py` | Popups, tabs and separate browser contexts |
| `tests/ui/test_drag_and_drop.py` | Mouse-based and HTML5 drag and drop |
| `tests/ui/test_keyboard_and_mouse.py` | Key presses, typing, right-click, hover |
| `tests/ui/test_file_upload_download.py` | File upload and download |
| `test_dynamic_loading_flaky.py` | **Fails on purpose** (timing) - input for the failure-triage agent |
| `test_order_amount_assertion.py` | **Fails on purpose** (wrong data) - input for the failure-triage agent |

## Key concepts

- **Page Object Model** - each page class holds its locators and actions; each action
  returns the next page object, so tests read like the user journey.
- **API + UI** - test data (orders) is created through the API, then verified in the UI.
  Faster and more reliable than clicking through checkout.
- **Fixtures** (`conftest.py`) - `browserInstance` launches the browser and closes it after
  the test; `--browser_name` and `--url_name` are custom command-line options.
- **Data-driven** - test data lives in JSON files and is fed in with `parametrize`.
- **BDD** - pytest-bdd scenarios reuse the same page objects and API helpers.

## How to run

```bash
pip install -r requirements.txt
playwright install

pytest                                   # all tests
pytest test_framework_web_api.py         # one file
pytest -m smoke                          # tests marked smoke
pytest -n 3                              # 3 parallel workers
pytest --browser_name firefox            # custom browser option
pytest --html=report.html                # HTML report
```