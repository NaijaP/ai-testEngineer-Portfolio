"""Run the Playwright regression, triage the failures with the agent, retry the safe ones once,
then try to self-heal the locator of whatever still fails.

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
AGENT_MODULE = "flaky_test_triage_agent.agent_for_flakyTest_triage"
HEALER_MODULE = "self_healing_agent.locator_healer"

def venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


IN_CI = os.environ.get("GITHUB_ACTIONS") == "true"


def start_section(title: str) -> None:
    """In GitHub Actions the section can be folded; on a laptop it is a plain heading."""
    print(f"::group::{title}" if IN_CI else f"\n=== {title} ===", flush=True)


def end_section() -> None:
    if IN_CI:
        print("::endgroup::", flush=True)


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
    #   -> tests/network/test_network1.py::test_Network_1[chromium]
    return classname.replace(".", "/") + ".py::" + name


def safe_names_from_agent(agent_output: str) -> list:
    """Test names the agent labelled SAFE_TO_RETRY: lines like '[SAFE_TO_RETRY] test_name[chromium]'."""
    return re.findall(r"^\[SAFE_TO_RETRY\]\s+(.+?)\s*$", agent_output, re.MULTILINE)


def agent_reasons(agent_output: str) -> dict:
    """{test name: one-line reason} from the triage agent's 'Why:' / 'Reason:' lines."""
    reasons, current = {}, None
    for line in agent_output.splitlines():
        header = re.match(r"^\[(?:SAFE_TO_RETRY|NEEDS_HUMAN_REVIEW)\]\s+(.+?)\s*$", line)
        if header:
            current = header.group(1)
            continue
        detail = re.match(r"^\s+(?:Why|Reason):\s+(.+?)\s*$", line)
        if detail and current:
            reasons[current] = detail.group(1)
    return reasons


def healer_suggestions(healer_output: str) -> dict:
    """{'classname::test_name': suggested locator} for the fixes the healer verified."""
    suggestions, current = {}, None
    for line in healer_output.splitlines():
        header = re.match(r"^\[LOCATOR_FIX_VERIFIED\]\s+(.+?)\s*$", line)
        if header:
            current = header.group(1)
            continue
        suggestion = re.match(r"^\s+Suggested:\s+(.+?)\s*$", line)
        if suggestion and current:
            suggestions[current] = suggestion.group(1)
            current = None
    return suggestions


def short(name: str) -> str:
    """test_login[chromium] -> test_login (keeps the summary table narrow)."""
    return name.split("[")[0]


def md(text: str) -> str:
    return text.replace("|", "\\|")


def write_summary(markdown: str) -> None:
    """Show the result on the GitHub run page. Does nothing outside GitHub Actions."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(markdown + "\n")


def run_agent(module: str, args: list) -> str:
    """Run an agent module with the ai-agents venv and return what it printed."""
    result = subprocess.run(
        [str(venv_python(AGENT_DIR / ".venv")), "-m", module, *args],
        cwd=AGENT_DIR,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    return result.stdout


def run_pytest(args: list, report: Path) -> int:
    return subprocess.run(
        [str(venv_python(ROOT / ".venv")), "-m", "pytest", "--junitxml", str(report), *args],
        cwd=PW_DIR,
    ).returncode


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)   # keep our prints in order with pytest's output when piped
    for path in (REPORT, RETRY_REPORT):
        path.unlink(missing_ok=True)   # never read a stale report from an earlier run

    start_section("1. Running the Playwright regression")
    first_code = run_pytest(sys.argv[1:], REPORT)
    end_section()
    if not REPORT.exists():
        print("No report was produced: the run itself broke, so there is nothing to triage.")
        return first_code or 1

    outcomes = read_outcomes(REPORT)
    total = len(outcomes)
    if total == 0:
        print("No tests were selected - check the -m expression.")
        write_summary("## ⚠️ No tests were selected\n\nCheck the marker expression.")
        return 1

    failed = [key for key, result in outcomes.items() if result == "failed"]
    if not failed:
        print("=== All tests passed - no triage needed ===")
        write_summary(f"## ✅ All {total} tests passed\n\nNo triage was needed.")
        return 0

    start_section(f"2. {len(failed)} failure(s) - calling the triage agent")
    agent_output = run_agent(AGENT_MODULE, [str(REPORT)])
    print(agent_output)
    end_section()

    safe_names = safe_names_from_agent(agent_output)
    to_retry = [key for key in failed if key[1] in safe_names]
    passed_on_retry = set()

    if to_retry:
        start_section(f"3. Retrying the {len(to_retry)} test(s) the agent called safe (once)")
        run_pytest([pytest_id(*key) for key in to_retry], RETRY_REPORT)
        end_section()
        if RETRY_REPORT.exists():
            retry_outcomes = read_outcomes(RETRY_REPORT)
            passed_on_retry = {key for key in to_retry if retry_outcomes.get(key) == "passed"}
    else:
        print("=== 3. Nothing was called safe to retry ===")

    flaky = [key for key in to_retry if key in passed_on_retry]
    still_failing = [key for key in failed if key not in flaky]

    fixable, suggestions = [], {}
    if still_failing:
        start_section(f"4. Trying to self-heal the {len(still_failing)} test(s) that still fail")
        healer_output = run_agent(HEALER_MODULE, [str(REPORT), *[name for _, name in still_failing]])
        print(healer_output)
        end_section()
        suggestions = healer_suggestions(healer_output)
        fixable = [key for key in still_failing if f"{key[0]}::{key[1]}" in suggestions]

    real_after_retry = [key for key in to_retry if key not in passed_on_retry and key not in fixable]
    human_review = [key for key in failed if key not in to_retry and key not in fixable]

    print("\n=== 5. Final decision ===")
    print(f"FLAKY - failed first, passed on retry ({len(flaky)})")
    for classname, name in flaky:
        print(f"   - {pytest_id(classname, name)}")
    print(f"LOCATOR FIX FOUND - passes with the suggested locator, a human applies it ({len(fixable)})")
    for classname, name in fixable:
        print(f"   - {pytest_id(classname, name)}")
    print(f"NEEDS HUMAN REVIEW - safe to retry, but failed again ({len(real_after_retry)})")
    for classname, name in real_after_retry:
        print(f"   - {pytest_id(classname, name)}")
    print(f"NEEDS HUMAN REVIEW - flagged by the agent ({len(human_review)})")
    for classname, name in human_review:
        print(f"   - {pytest_id(classname, name)}")

    # The same result as a table on the GitHub run page (one row per failed test).
    reasons = agent_reasons(agent_output)
    rows = []
    for classname, name in flaky:
        rows.append(("🟢 Flaky", short(name), "Failed first, passed on the retry."))
    for classname, name in fixable:
        locator = suggestions[f"{classname}::{name}"]
        rows.append(("🛠️ Locator fix", short(name), f"Passes with `{locator}`. A human applies it."))
    for classname, name in real_after_retry:
        rows.append(("🟠 Failed again", short(name),
                     f"Agent called it safe to retry, but it failed again. {reasons.get(name, '')}"))
    for classname, name in human_review:
        rows.append(("🔴 Needs review", short(name), f"Agent: {reasons.get(name, '')}"))

    lines = [
        "## 🧪 Regression + AI triage",
        "",
        f"**{total} tests ran · {total - len(failed)} passed · {len(failed)} failed**",
        "",
        "| Result | Count |",
        "|---|---|",
        f"| 🟢 Flaky (passed on retry) | {len(flaky)} |",
        f"| 🛠️ Locator fix found | {len(fixable)} |",
        f"| 🟠 Safe to retry, failed again | {len(real_after_retry)} |",
        f"| 🔴 Flagged by the agent | {len(human_review)} |",
        "",
        "### Details",
        "",
        "| Result | Test | Why |",
        "|---|---|---|",
    ]
    lines += [f"| {result} | `{test}` | {md(why)} |" for result, test, why in rows]
    write_summary("\n".join(lines))

    # Green only when every failure was flaky and passed on retry. A found locator fix still
    # means the test file is broken until a human applies it.
    return 0 if not real_after_retry and not human_review and not fixable else 1


if __name__ == "__main__":
    sys.exit(main())