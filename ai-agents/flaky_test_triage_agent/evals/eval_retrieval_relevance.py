"""Judged retrieval eval: is what FAISS returned actually relevant to the query?

The deliberate counterpart to eval_retrieval.py. Both run the SAME 4 queries from the SAME
golden file against the SAME index - only the grading differs:

  eval_retrieval.py            exact match   is `expected_source` in the results?
  eval_retrieval_relevance.py  LLM judge     is the retrieved text relevant to the query?

They answer different questions, which is the point of keeping both:

  * Exact match catches the failure that matters to this agent. All 7 patterns here are
    Selenium flakiness, so a broken retrieval still returns something plausible - swap
    'Stale Element Reference' for 'Element Click Intercepted' and a relevance judge is
    fairly happy, while the agent's verdict is now wrong. Only the answer key catches that.
  * The judge catches what the answer key cannot: whether the OTHER chunks returned
    alongside the right one are useful or noise. top_k=2 means the agent always sees a
    second chunk that nothing has ever graded. With no label for "is chunk 2 any good",
    there is nothing to compare against - so this is the assay, and it needs a marker.

ContextualRelevancyMetric scores the proportion of statements in the retrieved text that
are relevant to the input, so it is finer-grained than a boolean relevant/not - a score of
~0.5 is the honest reading of "one of the two chunks earned its place".

Needs ANTHROPIC_API_KEY. One judge call per case, so 4 calls per run. Do not put this in
the on-every-push CI tier; eval_retrieval.py is the free one.
"""
import json
import sys
from pathlib import Path

from deepeval.metrics import ContextualRelevancyMetric
from deepeval.test_case import LLMTestCase

from flaky_test_triage_agent.graph import flaky_pattern_store
from shared.anthropic_judge import AnthropicJudge  # GUESSED: folded import, real path unknown

EVALS_DIR = Path(__file__).parent

# 0.5 because top_k=2 and only one chunk is ever the intended match - demanding more would
# fail every case by design. Raise it only if top_k drops to 1.
RELEVANCY_THRESHOLD = 0.5


def main() -> int:
    cases = json.loads((EVALS_DIR / "golden_retrieval_cases.json").read_text())

    # async_mode=False keeps one case's output from interleaving with the next in a script.
    metric = ContextualRelevancyMetric(
        threshold=RELEVANCY_THRESHOLD,
        model=AnthropicJudge(),
        include_reason=True,
        async_mode=False,
    )

    passed = 0
    for case in cases:
        results = flaky_pattern_store.search(case["query"], top_k=2)
        retrieved_text = [r["metadata"]["text"] for r in results if r["metadata"]]
        if not retrieved_text:
            print(f"[FAIL] '{case['query'][:60]}...' -> retrieved nothing")
            continue

        # No actual_output: ContextualRelevancyMetric only requires input + retrieval_context,
        # because it grades the retrieval step and never looks at a generated answer.
        metric.measure(
            LLMTestCase(
                input=case["query"],
                actual_output="",
                retrieval_context=retrieved_text,
            )
        )

        passed += metric.success
        status = "PASS" if metric.success else "FAIL"
        print(f"\n[{status}] '{case['query'][:60]}...'")
        print(f"  score: {metric.score:.2f} (threshold {RELEVANCY_THRESHOLD})")
        print(f"  judge: {metric.reason}")

    print(f"\nRetrieval-relevance eval: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
