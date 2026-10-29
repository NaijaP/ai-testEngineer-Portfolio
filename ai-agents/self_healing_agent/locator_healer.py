"""Self-healing step: propose a new locator for a test that failed because its locator no longer matches.

Reads the pytest JUnit XML. For each failed test that has a page outline (aria_snapshot property),
asks the LLM for one replacement locator and checks it exists on the page.
It only proposes - it never edits test files.

Run from the ai-agents folder:
    python -m self_healing_agent.locator_healer ../playwright-tests/reports/results.xml
"""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from shared.llm import get_llm

ROOT = Path(__file__).resolve().parents[2]          # repo root
PLAYWRIGHT_DIR = ROOT / "playwright-tests"
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

LOCATOR_RE = re.compile(
    r'(?:page\.)?get_by_(?:role\("\w+",\s*name="[^"\\]+"\)|(?:label|placeholder|text)\("[^"\\]+"\))'
)

SYSTEM_PROMPT = """You repair broken Playwright (Python) locators.
You get the failing test line, the error, and an outline of the page at the moment of failure.

Rules:
- Propose ONE replacement for the locator that failed, keeping the same intent (same element, same action).
- Use only elements that exist in the page outline. Never invent an element.
- Use one of these forms: get_by_role("<role>", name="<name>"), get_by_label("<text>"),
  get_by_placeholder("<text>"), get_by_text("<text>"). Prefer them in that order.
- If no element in the outline plausibly matches, return null.
- Answer with JSON only, no other text: {"locator": "<python expression or null>", "reason": "<one sentence>"}
"""


def _mask_typed_values(outline: str) -> str:
    # keep the field, drop what was typed into password-like fields
    return re.sub(r'(textbox "[^"]*(?:[Pp]ass)[^"]*"):.*', r"\1", outline)


def failed_tests_with_outline(xml_path: str) -> list[dict]:
    tests = []
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        failure = case.find("failure")
        if failure is None:
            continue
        outline = next((p.get("value") for p in case.iter("property") if p.get("name") == "aria_snapshot"), None)
        if not outline:
            continue
        # the first ">" line in the traceback is the test's own failing line
        failing_line = next((ln.lstrip("> ").strip() for ln in (failure.text or "").splitlines()
                             if ln.startswith(">")), "")
        tests.append({
            "name": f'{case.get("classname")}::{case.get("name")}',
            "failing_line": failing_line,
            "error": (failure.get("message") or "").strip(),
            "outline": _mask_typed_values(outline),
        })
    return tests


def propose_locator(test: dict) -> dict:
    llm = get_llm(max_tokens=1024)
    reply = llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("human", f"Failing line:\n{test['failing_line']}\n\nError:\n{test['error']}\n\nPage outline:\n{test['outline']}"),
    ]).text
    reply = re.sub(r"^```(?:json)?|```$", "", reply.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(reply)
    except json.JSONDecodeError:
        return {"locator": None, "reason": f"model did not return JSON: {reply[:80]}"}

def exists_in_outline(locator: str, outline: str) -> bool:
    """The LLM can invent elements, so check the suggestion against the real page outline."""
    if not LOCATOR_RE.fullmatch(locator.strip()):
        return False
    role = re.search(r'get_by_role\(\s*"(\w+)"\s*,\s*name\s*=\s*"([^"]+)"', locator)
    if role:
        kind, name = role.group(1), role.group(2).lower()
        return any(
            line.strip().lstrip("- ").startswith(kind) and name in line.lower()
            for line in outline.splitlines()
        )
    other = re.search(r'get_by_(?:label|placeholder|text)\(\s*"([^"]+)"', locator)
    return bool(other) and other.group(1).lower() in outline.lower()

def broken_locator(test: dict) -> str | None:
    """The locator that failed, cut out of the failing line, e.g. page.get_by_role("button", name="Sign in").

    Tests that fail on the same locator get one shared LLM call.
    """
    match = re.match(r'(page\.get_by_\w+\((?:[^()]|\([^()]*\))*\))', test["failing_line"])
    return match.group(1) if match else None


def is_locator_problem(test: dict) -> bool:
    """Cheap filter, no LLM: only a timeout that was 'waiting for' an element can be a broken locator.

    Value mismatches (assert 251 == 325), network errors and closed browsers never reach the healer.
    """
    error = test["error"]
    return "Timeout" in error and "waiting for" in error

def healed_source(source: str, failing_line: str, locator: str) -> str | None:
    """Return the test source with the broken locator swapped for the suggested one."""
    match = re.match(r'(page\.get_by_\w+\((?:[^()]|\([^()]*\))*\))', failing_line)
    if not match or match.group(1) not in source:
        return None
    new = locator if locator.startswith("page.") else f"page.{locator}"
    return source.replace(match.group(1), new)


def verify_by_running(test: dict, locator: str) -> bool:
    """Run the test once with the suggested locator, using a temporary copy of the test file."""
    classname, test_name = test["name"].split("::", 1)
    source_path = PLAYWRIGHT_DIR / (classname.replace(".", "/") + ".py")
    fixed = healed_source(source_path.read_text(encoding="utf-8"), test["failing_line"], locator)
    if fixed is None:
        return False
    copy_path = source_path.with_name("test_healed_" + source_path.name.removeprefix("test_"))
    try:
        copy_path.write_text(fixed, encoding="utf-8")
        result = subprocess.run(
            [str(PYTHON), "-m", "pytest", str(copy_path), "-k", test_name.split("[")[0],
             "-o", "addopts=", "-q"],
            cwd=PLAYWRIGHT_DIR, capture_output=True, text=True, timeout=180,
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        copy_path.unlink(missing_ok=True)


def main(xml_path: str, only: list[str] | None = None) -> None:
    skipped = 0     # failures filtered out without an LLM call
    llm_calls = 0   # LLM calls actually made
    groups: dict[str, list[dict]] = {}   # broken locator -> tests that fail on it

    # Part 1: drop what cannot be a locator problem, group the rest by the broken locator
    for test in failed_tests_with_outline(xml_path):
        if only and test["name"].split("::", 1)[1] not in only:
            continue
        if not is_locator_problem(test):
            print(f"[SKIPPED] {test['name']}")
            print("  Not a locator problem (no 'waiting for' timeout in the error)")
            skipped += 1
            continue
        # a locator we cannot cut out of the line becomes its own group
        key = broken_locator(test) or test["failing_line"]
        groups.setdefault(key, []).append(test)

    # Part 2: ask the LLM once per broken locator, then check and verify every test in the group
    for broken, tests in groups.items():
        proposal = propose_locator(tests[0])    # the first test's page stands in for the group
        llm_calls += 1
        locator = proposal.get("locator")
        if len(tests) > 1:
            print(f"({len(tests)} tests fail on {broken} - one LLM call for all of them)")

        for test in tests:
            on_page = bool(locator) and exists_in_outline(locator, test["outline"])
            verified = on_page and verify_by_running(test, locator)

            if verified:
                label = "LOCATOR_FIX_VERIFIED"
            elif on_page:
                label = "LOCATOR_FIX_NOT_VERIFIED"
            else:
                label = "NO_FIX"
            print(f"[{label}] {test['name']}")
            print(f"  Failing line: {test['failing_line']}")
            print(f"  Suggested:    {locator if on_page else None}")
            print(f"  Why:          {proposal.get('reason') if on_page else 'no matching element on the page'}")
            if on_page:
                print(f"  Test passes with it: {'yes' if verified else 'no / could not run'}")

    total = sum(len(tests) for tests in groups.values())
    print(f"\nHealer summary: {llm_calls} LLM call(s) for {total} locator failure(s), "
          f"{skipped} skipped (not a locator problem)")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])