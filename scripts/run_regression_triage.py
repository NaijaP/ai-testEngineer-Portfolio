"""Run the Playwright regression, triage the failures with the agent, retry the safe ones once.

Usage (from the repo root):
    python scripts/run_regression_triage.py [pytest arguments]
Anything after the script name goes to the first pytest run (for example -m smoke).
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PW_DIR = ROOT / "playwright-tests"
AGENT_DIR = ROOT / "ai-agents"
REPORT = PW_DIR / "reports" / "results.xml"
RETRY_REPORT = PW_DIR / "reports" / "results_retry.xml"
AGENT_MODULE = "flaky_test_triage_agent.agent"   # change if you renamed agent_for_flakyTest_triage.py


def venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def read_outcomes(xml_path: Path) -> dict:
    """{(classname, name): 'passed' | 'failed' | 'skipped'} for every test in a pytest XML report."""
    outcomes = {}
    for tc in ET.parse(xml_path).getroot().iter("testcase"):
        key = (tc.get("classname", ""), tc.get("name", ""))
        if tc.find("failure") is not None or tc.find("error") is not None:
            outcomes[key] = "failed"
        elif tc.find("skipped") is not None:
            outcomes[key] = "skipped"
        else:
            outcomes[key] = "passed"
    return outcomes


def pytest_id(classname: str, name: str) -> str:
    # tests.network.test_Network1 + test_Network_1[chromium]
    #   -> tests/network/test_Network1.py::test_Network_1[chromium]
    return classname.replace(".", "/") + ".py::" + name


def safe_names_from_agent(agent_output: str) -> list:
    """Test names the agent labelled SAFE_TO_RETRY: lines like '[SAFE_TO_RETRY] test_name[chromium]'."""
    return re.findall(r"^\[SAFE_TO_RETRY\]\s+(.+?)\s*$", agent_output, re.MULTILINE)


def run_pytest(args: list, report: Path) -> int:
    return subprocess.run(
        [str(venv_python(ROOT / ".venv")), "-m", "pytest", "--junitxml", str(report), *args],
        cwd=PW_DIR,
    ).returncode


def main() -> int:
    for path in (REPORT, RETRY_REPORT):
        path.unlink(missing_ok=True)   # never read a stale report from an earlier run

    print("=== 1. Running the Playwright regression ===")
    first_code = run_pytest(sys.argv[1:], REPORT)
    if not REPORT.exists():
        print("No report was produced: the run itself broke, so there is nothing to triage.")
        return first_code or 1

    outcomes = read_outcomes(REPORT)
    failed = [key for key, result in outcomes.items() if result == "failed"]
    if not failed:
        print("=== All tests passed - no triage needed ===")
        return 0

    print(f"\n=== 2. {len(failed)} failure(s) - calling the triage agent ===")
    agent = subprocess.run(
        [str(venv_python(AGENT_DIR / ".venv")), "-m", AGENT_MODULE, str(REPORT)],
        cwd=AGENT_DIR,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    print(agent.stdout)

    safe_names = safe_names_from_agent(agent.stdout)
    to_retry = [key for key in failed if key[1] in safe_names]
    passed_on_retry = set()

    if to_retry:
        print(f"=== 3. Retrying the {len(to_retry)} test(s) the agent called safe (once) ===")
        run_pytest([pytest_id(*key) for key in to_retry], RETRY_REPORT)
        if RETRY_REPORT.exists():
            retry_outcomes = read_outcomes(RETRY_REPORT)
            passed_on_retry = {key for key in to_retry if retry_outcomes.get(key) == "passed"}
    else:
        print("=== 3. Nothing was called safe to retry ===")

    flaky = [key for key in to_retry if key in passed_on_retry]
    real_after_retry = [key for key in to_retry if key not in passed_on_retry]
    human_review = [key for key in failed if key not in to_retry]

    print("\n=== 4. Final decision ===")
    print(f"FLAKY - failed first, passed on retry ({len(flaky)})")
    for classname, name in flaky:
        print(f"   - {pytest_id(classname, name)}")
    print(f"NEEDS HUMAN REVIEW - safe to retry, but failed again ({len(real_after_retry)})")
    for classname, name in real_after_retry:
        print(f"   - {pytest_id(classname, name)}")
    print(f"NEEDS HUMAN REVIEW - flagged by the agent ({len(human_review)})")
    for classname, name in human_review:
        print(f"   - {pytest_id(classname, name)}")

    # The regression only counts as green when every failure was flaky and passed on retry.
    return 0 if not real_after_retry and not human_review else 1


if __name__ == "__main__":
    sys.exit(main())