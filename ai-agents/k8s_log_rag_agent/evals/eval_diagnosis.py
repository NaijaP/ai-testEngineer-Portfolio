import json
import sys
from pathlib import Path

from k8s_log_rag_agent.agent import ask

EVALS_DIR = Path(__file__).parent


def main() -> int:
    cases = json.loads((EVALS_DIR / "golden_diagnosis_cases.json").read_text())

    passed = 0
    for case in cases:
        answer = ask(case["query"])
        hit = case["expected_answer_contains"].lower() in answer.lower()
        passed += hit
        status = "PASS" if hit else "FAIL"
        print(f"\n[{status}] {case['query'][:60]}... -> expected '{case['expected_answer_contains']}'")
        print(f"--- agent output ---\n{answer}\n")

    print(f"Diagnosis eval: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
