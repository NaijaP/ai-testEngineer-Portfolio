import json
import sys
from pathlib import Path

from flaky_test_triage_agent.graph_for_flakyTest_triage import flaky_pattern_store

EVALS_DIR = Path(__file__).parent


def main() -> int:
    cases = json.loads((EVALS_DIR / "golden_retrieval_cases.json").read_text())

    passed = 0
    for case in cases:
        results = flaky_pattern_store.search(case["query"], top_k=2)
        sources = [r["metadata"].get("source", "") for r in results if r["metadata"]]
        hit = case["expected_source"] in sources
        passed += hit
        status = "PASS" if hit else "FAIL"
        print(f"[{status}] '{case['query'][:60]}...' -> expected '{case['expected_source']}' in {sources}")

    print(f"\nRetrieval eval: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
