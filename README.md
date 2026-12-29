# AI Test Engineer Portfolio

[![Playwright tests](https://github.com/NaijaP/ai-testEngineer-Portfolio/actions/workflows/playwright-tests.yml/badge.svg?branch=main)](https://github.com/NaijaP/ai-testEngineer-Portfolio/actions/workflows/playwright-tests.yml)

Python + Playwright + pytest test automation, plus AI agents that triage test failures and propose fixes for broken locators,
and LLM evaluation of AI agents with DeepEval.

- `deepeval-evals/` - LLM evaluation with DeepEval: a tool-calling support agent, a RAG agent and a multi-turn chatbot, scored by an LLM judge and failing on low scores ([details and results](deepeval-evals/README.md))
- `playwright-tests/` - UI, API, network-mocking and BDD tests ([structure](playwright-tests/PROJECT_STRUCTURE.md))
- `ai-agents/` - flaky-test triage agent, self-healing locator step, and a Kubernetes runbook RAG agent (Gemini + LangGraph + FAISS)
- `scripts/run_regression_triage.py` - runs the suite, triages failures, retries the safe ones, tries to heal broken locators, gives a final decision
- `.github/workflows/` - GitHub Actions: smoke tests on pull requests, weekly full regression, manual LLM evals, manual AI triage run, Docker image build and publish
- `triage.Dockerfile` and `playwright-tests/Dockerfile` - the two Docker images (see [Run in Docker](#run-in-docker))
- `k8s/` - Kubernetes Jobs that run the tests and the triage flow (see [Run on Kubernetes](#run-on-kubernetes))

## LLM evaluation (DeepEval)

`deepeval-evals/` tests AI systems the way the rest of this repository tests web apps: goldens (test data), metrics
(assertions) and a pass/fail result per case. Everything runs on free open-weight models on Groq: the agents use
Qwen, the judge that scores them is a different, stronger model (GPT-OSS).

| System under test | What is evaluated |
|---|---|
| Support agent (LangGraph + an MCP tool) | task completion, tool correctness, answer correctness, tool efficiency, prompt alignment, relevancy |
| RAG agent (policy documents) | retrieval precision and recall, faithfulness, relevancy, a custom "no unsupported claims" check |
| Chatbot (multi-turn) | turn relevancy, knowledge retention, conversation completeness |
| Safety | bias, toxicity, PII leakage |

**Example finding:** asked about medicines, which no policy covers, the agent guessed "typically non-returnable".
DeepEval's Faithfulness scored it 1.00, because nothing in the documents contradicts the guess. A custom metric that
requires every claim to be supported scored it 0.40 and caught it.

![DeepEval metrics for one RAG question, with the judge's reason for each score](docs/Deepeval-rag-metrics-report.png)

What the evals found, with the cause of every failure (the agent, the test data or the judge), is in
[deepeval-evals/README.md](deepeval-evals/README.md#results). Setup and commands are there too.

## What the Playwright tests cover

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

### Run in Docker

No Python or browser setup needed, only Docker.

**The test suite** (smoke tests by default):

```
cd playwright-tests
docker build -t portfolio-tests .
docker run --rm -v "${PWD}/reports:/app/reports" portfolio-tests
docker run --rm -v "${PWD}/reports:/app/reports" portfolio-tests -m "not triage_demo"   # full regression
```

The HTML report and JUnit XML appear in `playwright-tests/reports/`.

**The whole AI flow** (regression, triage agent, retry, self-healing) in one image, built from the repo root. The Google key is passed at run time and is never stored in the image:

```
docker build -f triage.Dockerfile -t portfolio-triage .
docker run --rm --env-file ai-agents/.env -v "${PWD}/playwright-tests/reports:/app/playwright-tests/reports" portfolio-triage
```

`ai-agents/.env` must contain `GOOGLE_API_KEY=...` with no quotes: Docker keeps quotes as part of the value, so a quoted key is rejected. The container ends with a non-zero code when the demo tests fail, which is expected.

### Run on Kubernetes

The Jobs in `k8s/` run the images as one-off Kubernetes Jobs. Tried on the Kubernetes built into Docker Desktop (Settings, Kubernetes, enable). They use the images built on the same machine (`imagePullPolicy: IfNotPresent`), so build them first as shown above.

```
kubectl apply -f k8s/tests-job.yaml            # smoke tests, should end Complete 1/1
kubectl logs job/portfolio-tests               # pytest output

kubectl apply -f k8s/tests-job-failing.yaml    # the demo tests that fail on purpose, Job ends Failed
kubectl logs job/portfolio-tests-failing --tail=40
```

The whole AI flow needs the Google key as a Kubernetes Secret (`.env` without quotes). The Job reads it as an environment variable, so the key is never in the image or in git:

```
kubectl create secret generic google-api --from-env-file=ai-agents/.env
kubectl apply -f k8s/triage-job.yaml
kubectl logs -f job/portfolio-triage
```

`apply` starts the work; `logs` only shows the output. Jobs cannot be applied twice under the same name, so clean up with `kubectl delete job portfolio-tests portfolio-tests-failing portfolio-triage`.

## CI (GitHub Actions)

| Workflow | When it runs | What it does |
|---|---|---|
| `playwright-tests.yml` | Pull requests and pushes to `main` that change `playwright-tests/`; weekly (Monday); manually | Smoke tests (`-m smoke`) on push/PR; the full regression on the schedule. Uploads the HTML and JUnit reports as an artifact. On a failure on `main` it opens an issue. |
| `regression-triage.yml` | Manually (input: markers, default `triage_demo`) | Runs the whole AI triage flow and writes the result table to the run summary. Needs the `GOOGLE_API_KEY` repository secret. |
| `deepeval-evals.yml` | Manually (input: `rag`, `agent`, `chatbot` or `safety`) | Runs one group of LLM evals and uploads the HTML reports, also when an eval fails. Manual because scores vary between runs and the free judge has a daily limit. Needs the `GROQ_API_KEY` repository secret. |
| `docker-images.yml` | Pull requests and pushes to `main` that change the images; manually | Builds both images and runs the smoke tests inside the tests image. Pushes to `main` and manual runs also publish to `ghcr.io` (tagged `latest` and with the commit SHA). |

To see a report: Actions tab, open the run, the **Summary** shows the result and **Artifacts** at the bottom holds `report.html`.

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

*Run summary from GitHub Actions (demo run on the four tests that fail on purpose, `-m triage_demo`): the agent separates a flaky-looking timing test, a verified locator fix, and two real failures that need a human. The agent's wording changes a little between runs.*

## Playwright MCP

`tests/playwright_mcp/` holds tests that were drafted with [Playwright MCP](https://github.com/microsoft/playwright-mcp)
(an AI assistant exploring the real site through a browser), then reviewed and edited by hand.
They are ordinary pytest tests and do not need MCP to run.

Setup used (Claude Code): `claude mcp add playwright -- npx @playwright/mcp@latest`