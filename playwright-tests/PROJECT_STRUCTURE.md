# Project Structure

Python + Playwright + pytest test automation framework for
[rahulshettyacademy.com](https://rahulshettyacademy.com/client) (e-commerce app with a REST API),
[the-internet.herokuapp.com](https://the-internet.herokuapp.com) (UI practice cases) and
[dummyjson.com](https://dummyjson.com) (API tests).

## Folder layout

```
playwright-tests/
├── conftest.py              Shared fixtures and command-line options
├── pytest.ini               pytest settings: import path, test folder, BDD folder, markers
├── requirements.txt         Python dependencies
├── Dockerfile               Builds an image that runs the tests (headed browsers on a virtual screen)
├── .dockerignore            Keeps the local venv and old reports out of the image
│
├── pageObjects/             Page Object Model - one class per page
│   ├── login.py             LoginPage: open the app, log in -> DashboardPage
│   ├── dashboard.py         DashboardPage: open orders -> OrdersHistoryPage
│   ├── ordersHistory.py     OrdersHistoryPage: open an order by id -> OrderDetailsPage
│   └── orderDetails.py      OrderDetailsPage: verify the "Thank you" message
│
├── utils/
│   ├── apiBase.py           API helper: login + create order (fixed test user)
│   ├── apiBaseFramework.py  API helper: same, with the user passed in
│   ├── credentials.py       valid_user(), invalid_user(), user_by_email() - reads credentials.json
│   └── paths.py             ROOT_DIR, DATA_DIR, ASSETS_DIR - one place for file paths
│
├── data/                    Test data as JSON
│   ├── credentials.json     Valid users and the invalid_user (wrong password) for the e-commerce app
│   └── login_cases.json     Login scenarios for the data-driven test
│
├── features/                BDD feature files (Gherkin)
│   └── orderTransaction.feature
│
├── assets/                  Files used by the upload tests
│   └── upload_sample.txt
│
└── tests/
    ├── api/                 Pure API tests against dummyjson.com (no browser)
    ├── e2e/                 API sets up the data, UI verifies it (incl. BDD)
    ├── network/             Browser tests that mock or intercept requests
    ├── ui/                  Browser UI tests
    ├── triage_demo/         Tests that fail on purpose (input for the triage agent)
    └── playwright_mcp/      Tests drafted with Playwright MCP, then reviewed by me (own page objects)
```

## Rest of the repository

```
.
├── playwright-tests/        This project (above)
├── ai-agents/               Triage agent, self-healing locator step, Kubernetes runbook RAG agent
├── deepeval-evals/          LLM evaluation (DeepEval) of a support agent, a RAG agent and a chatbot
├── scripts/
│   └── run_regression_triage.py   Runs the suite, triages failures, retries, heals locators, final decision
├── triage.Dockerfile        Image for the whole AI flow (tests + agents); build from the repo root
├── .dockerignore            Keeps .env files, venvs, reports and .git out of that image
├── k8s/
│   ├── tests-job.yaml           Job: smoke tests from the tests image
│   ├── tests-job-failing.yaml   Job: the demo tests that fail on purpose
│   └── triage-job.yaml          Job: the whole flow; reads GOOGLE_API_KEY from the Secret `google-api`
├── .github/workflows/
│   ├── playwright-tests.yml     Smoke on push/PR, full regression weekly or by hand, issue on failure
│   ├── regression-triage.yml    Manual: the AI triage flow with a summary table
│   └── docker-images.yml        Manual: build, test and publish both images to ghcr.io
└── docs/                    Screenshots used by the README
```

## Test files

| File | What it covers |
|---|---|
| `tests/api/test_dummyjson_auth.py` | Login, token, protected endpoint, 401 without a token |
| `tests/api/test_dummyjson_products.py` | Pagination, search, create/update/delete, 404 and invalid ids |
| `tests/api/test_dummyjson_cart.py` | Login, look up a product, add it to a cart, check the totals |
| `tests/e2e/test_framework_web_api.py` | End-to-end: create an order via API, verify it in the UI using page objects; data-driven from `credentials.json` |
| `tests/e2e/test_web_api.py` | Same flow written without page objects |
| `tests/e2e/test_pytest_bdd_test.py` | BDD step definitions for `orderTransaction.feature` (Scenario Outline with Examples) |
| `tests/network/test_network1.py` | Mock the orders API response (`route.fulfill`) |
| `tests/network/test_network2.py` | Modify a request (`route.continue_`) and inject a login token into localStorage |
| `tests/network/test_network_mocking.py` | Mock, modify, block and observe network traffic |
| `tests/ui/test_login_negative.py` | Wrong password and empty fields show errors |
| `tests/ui/test_data_driven_parameterized.py` | Data-driven tests with `@pytest.mark.parametrize` |
| `tests/ui/test_storage_state_reuse.py` | Log in once and reuse the session with `storage_state` |
| `tests/ui/test_playwrightBasics.py` | Browser launch, core locators, Firefox |
| `tests/ui/test_ui_validations_1.py` | Add items to cart, child window handling |
| `tests/ui/test_more_validations.py` | Hide/show, dialogs, hover, iframes, web tables |
| `tests/ui/test_web_first_assertions.py` | Auto-waiting `expect()` vs manual waits |
| `tests/ui/test_iframes.py` | iframes and nested frames |
| `tests/ui/test_shadow_dom.py` | Shadow DOM locators |
| `tests/ui/test_js_dialogs.py` | alert, confirm, prompt |
| `tests/ui/test_multiple_tabs.py` | Popups, tabs and separate browser contexts |
| `tests/ui/test_drag_and_drop.py` | Drag and drop |
| `tests/ui/test_keyboard_and_mouse.py` | Key presses, typing, right-click, hover |
| `tests/ui/test_file_upload_download.py` | File upload and download |
| `tests/triage_demo/test_dynamic_loading_flaky.py` | **Fails on purpose** (timing) - input for the failure-triage agent |
| `tests/triage_demo/test_order_amount_assertion.py` | **Fails on purpose** (wrong data) - input for the failure-triage agent |
| `tests/triage_demo/test_login_wrong_password.py` | **Fails on purpose** (wrong password, then the next step times out) - looks like a slow page, but a retry cannot fix it |
| `tests/triage_demo/test_self_healing_locator.py` | **Fails on purpose** (outdated locator on saucedemo.com) - input for the self-healing step, which proposes a working locator |
| `tests/playwright_mcp/test_saucedemo_checkout.py` | saucedemo.com happy path: login, add to cart, checkout, confirmation. Drafted with Playwright MCP, reviewed and edited by hand |

## Key concepts

- **Page Object Model** - each page class holds its locators and actions; each action
  returns the next page object, so tests read like the user journey.
- **API + UI** - test data (orders) is created through the API, then verified in the UI.
  Faster and more reliable than clicking through checkout.
- **API-only tests** - `playwright.request.new_context(...)` gives an HTTP client with no
  browser. The DummyJSON tests use it for auth, pagination, search and negative cases.
- **Fixtures** - most tests use Playwright's built-in `page` fixture. `conftest.py` adds a custom
  `browserInstance` (launches the browser, closes it after the test), used by the framework
  e2e and BDD tests. `--browser_name` and `--url_name` are custom command-line options and
  only affect tests that use `browserInstance`.
- **Credentials in one place** - `data/credentials.json` is read through `utils/credentials.py`;
  no test contains a password.
- **Data-driven** - test data lives in JSON files or `parametrize` lists.
- **BDD** - pytest-bdd scenarios reuse the same page objects and API helpers.
- **Markers** - `ui`, `api`, `smoke`, `triage_demo` (declared in `pytest.ini`).

## Paths and imports

- `pytest.ini` sets `pythonpath = .`, so imports always start from the project root:
  `from pageObjects.login import LoginPage`, `from utils.paths import DATA_DIR`.
- `testpaths = tests` makes `pytest` look for tests only in `tests/`.
- `bdd_features_base_dir = features` lets BDD tests find feature files by name:
  `scenarios("orderTransaction.feature")`.
- Test data and assets are loaded through `utils/paths.py` (`DATA_DIR`, `ASSETS_DIR`), never
  with paths relative to the current folder, so tests work wherever pytest is started from.

## How to run

Run from the `playwright-tests` folder:

```bash
pip install -r requirements.txt
playwright install

pytest                                        # all tests in tests/
pytest tests/api -v                           # API tests only
pytest tests/e2e/test_framework_web_api.py    # one file
pytest -m smoke                               # tests marked smoke
pytest -m "not triage_demo"                   # skip the tests that fail on purpose
pytest -o addopts=""                          # headless (clears --headed --slowmo from pytest.ini)
pytest -n 3                                   # 3 parallel workers
pytest --browser_name firefox                 # custom browser option (browserInstance tests)
pytest --html=report.html                     # HTML report
```

Docker, Kubernetes and the GitHub Actions workflows are described in the root `README.md`. The AI triage flow (`scripts/run_regression_triage.py`) is described there too.