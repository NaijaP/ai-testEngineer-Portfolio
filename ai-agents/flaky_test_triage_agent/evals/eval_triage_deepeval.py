"""End-to-end eval for the triage agent: run it for real, then let Claude judge the verdict.

This replaced a plain-Python version that graded with `"SAFE_TO_RETRY" in output`. A substring
check was too weak for prose output - it passes on text saying "this is NOT SAFE_TO_RETRY",
and it can't tell a correct verdict from a lucky guess made with no supporting pattern. The
GEval criteria below grades the reasoning, not just the label.

The deterministic counterpart is eval_retrieval.py, which tests the retrieval step alone with
no LLM and no API key - so when this eval goes red, that one says whether the search or the
model was at fault.

triage() is a plain input -> output function (one results_path in, one report out), so it
maps directly onto a single LLMTestCase per golden case - no ConversationalTestCase needed.
"""
import json
import sys
from pathlib import Path

from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

from flaky_test_triage_agent.agent import triage  # GUESSED: folded import
from shared.anthropic_judge import AnthropicJudge  # GUESSED: folded import, real path unknown

EVALS_DIR = Path(__file__).parent
APP_DIR = EVALS_DIR.parent


verdict_correctness = GEval(
    name="TriageVerdictCorrectness",
    model=AnthropicJudge(),
    criteria=(
        "The agent output must label each failure SAFE_TO_RETRY or NEEDS_HUMAN_REVIEW, matching "
        "the verdict named in 'expected_output'. SAFE_TO_RETRY is only correct if a genuinely "
        "matching known flaky pattern was found. A real assertion failure on business/domain "
        "data (DB fields, API responses, status codes) must be NEEDS_HUMAN_REVIEW even if the "
        "agent doesn't recognize the specific test."
    ),
    evaluation_params=[
        LLMTestCaseParams.INPUT,
        LLMTestCaseParams.ACTUAL_OUTPUT,
        LLMTestCaseParams.EXPECTED_OUTPUT,
    ],
)


def build_test_cases():
    cases = json.loads((EVALS_DIR / "golden_triage_cases.json").read_text())
    test_cases = []
    for case in cases:
        results_path = str(APP_DIR / case["results_path"])
        output = triage(results_path)
        test_cases.append(
            LLMTestCase(
                input=f"Triage the failures under: {results_path}",
                actual_output=output,
                expected_output=case["expected_verdict_contains"],
            )
        )
    return test_cases


def main() -> int:
    failures = 0
    for test_case in build_test_cases():
        try:
            assert_test(test_case, [verdict_correctness])
            print(f"[PASS] {test_case.input}")
        except AssertionError as e:
            failures += 1
            print(f"[FAIL] {test_case.input}\n{e}")

    print(f"\nDeepEval triage eval: {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
