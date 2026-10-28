# AI Test Engineer Portfolio

Python + Playwright + pytest test automation, plus an AI agent that triages test failures.

- `playwright-tests/` - UI, API, network-mocking and BDD tests ([structure](playwright-tests/PROJECT_STRUCTURE.md))
- `ai-agents/` - flaky-test triage agent and a Kubernetes runbook RAG agent (Gemini + LangGraph + FAISS)
- `scripts/run_regression_triage.py` - runs the suite, triages failures, retries the safe ones, gives a final decision

## What is tested

| Area | Folder | Site |
|---|---|---|
| UI (iframes, dialogs, shadow DOM, keyboard, drag and drop, uploads) | `tests/ui` | the-internet.herokuapp.com, rahulshettyacademy.com |
| Negative login (wrong password, empty fields) | `tests/ui/test_login_negative.py` | rahulshettyacademy.com |
| API (auth, products, pagination, search, cart, 404s) | `tests/api` | dummyjson.com |
| Network mocking and interception | `tests/network` | rahulshettyacademy.com |
| End to end: API creates data, UI verifies (incl. BDD) | `tests/e2e` | rahulshettyacademy.com |

Patterns used: Page Object Model, fixtures, parametrization, markers (`ui`, `api`, `smoke`), JSON test data, pytest-bdd.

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

`tests/triage_demo` fails on purpose. It is input for the triage agent.

## AI triage (optional)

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

Run the whole flow (Windows: `py`, Mac: `python3`):
```
py scripts\run_regression_triage.py -m "not triage_demo"
```

What happens:
1. Playwright runs and writes `reports/results.xml`.
2. If tests fail, the agent labels each one `SAFE_TO_RETRY` or `NEEDS_HUMAN_REVIEW`.
3. Only the safe ones are re-run once.
4. Final decision: **flaky** (failed, then passed on retry) or **needs human review**.