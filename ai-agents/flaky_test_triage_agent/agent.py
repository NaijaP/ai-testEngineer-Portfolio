import argparse
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from .graph import app

APP_DIR = Path(__file__).parent
DEMO_FIXTURE = str(APP_DIR / "fixtures" / "playwright_triage_demo.xml")

SYSTEM = SystemMessage(
    "You triage failed automated tests for an automated UI/API test suite. Given a "
    "test-results path (a single XML file or directory of them): first call "
    "parse_failures_from_report to see every real failure in that run, then call "
    "search_known_flaky_patterns once per failure using its failure_type/message as the "
    "query. For each failure, identify it by classname + test name and output one of:\n"
       "For each failure, output exactly one block like this, with a blank line between blocks:\n"
    "[SAFE_TO_RETRY] <test name>\n"
    "  Module:  <classname>\n"
    "  Pattern: <title of the matched pattern>\n"
    "  Why:     <one short line>\n"
    "or, when you are not sure or it is a real bug:\n"
    "[NEEDS_HUMAN_REVIEW] <test name>\n"
    "  Module:  <classname>\n"
    "  Reason:  <one short line>\n"    "Never mark something SAFE_TO_RETRY unless a retrieved pattern actually matches - a "
    "failure comparing real business/domain values (DB fields, API responses, status "
    "codes) that don't match expectations is a real bug, not a flake, even if you don't "
    "recognize the specific test. End with a one-line summary: how many SAFE_TO_RETRY vs "
    "NEEDS_HUMAN_REVIEW."
)


def triage(results_path: str) -> str:
    """Run the triage graph over a results path and return the agent's final report."""
    result = app.invoke(
        {"messages": [SYSTEM, HumanMessage(f"Triage the failures under: {results_path}")]}
    )
    return result["messages"][-1].text


def print_triage(results_path: str) -> None:
    print(f"=== Triage for {results_path} ===")
    print(triage(results_path))
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Triage failed tests from a local test run.")
    parser.add_argument(
        "results_path",
        nargs="?",
        help="A test-results directory (or single XML file) from a run you just did locally.",
    )
    parser.add_argument("results_path", help="Path to a pytest XML report (or a folder of them).")
    args = parser.parse_args()
    print_triage(args.results_path)

    if args.demo or not args.results_path:
        print("=== Demo: synthetic Selenium flake fixture - expected SAFE_TO_RETRY ===")
        print_triage(DEMO_FIXTURE)
    else:
        print_triage(args.results_path)

    sys.exit(0)
