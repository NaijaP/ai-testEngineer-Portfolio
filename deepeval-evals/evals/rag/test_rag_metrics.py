"""RAG metrics on the policy agent.

Contextual precision: are the relevant chunks ranked at the top?
Contextual recall:    did retrieval bring back everything the expected answer needs?
Answer relevancy:     does the answer address the question?
Faithfulness:         is the answer supported by the retrieved chunks (no hallucination)?
No Unsupported Claims (GEval): every policy claim backed by the retrieved texts, or an honest "not available".

One pytest test per golden (pause in between, see conftest.py); the test FAILS when a metric
is below its threshold.
"""

import pytest                                                      # NEW

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric,
                              ContextualRecallMetric, FaithfulnessMetric, GEval)   # CHANGED: GEval here
from deepeval.test_case import SingleTurnParams
from deepeval.tracing import observe, update_current_trace

from config import (JUDGE_MODEL, REPORT_DISPLAY, SYNC_RUN,        # CHANGED
                    assert_metrics_passed, load_goldens)

GOLDENS = load_goldens("rag_goldens_v1.json")                     # NEW: loaded once, one test each


@observe(name="rag_support_agent")
def rag_support_agent(user_input: str) -> str:
    from apps.rag_agent.rag_agent import rag_support_agent as _rag_support_agent

    golden = get_current_golden()
    if golden and golden.expected_output:
        # write the expected answer onto the trace
        update_current_trace(expected_output=golden.expected_output)
    # call the real agent
    return _rag_support_agent(user_input)


@pytest.mark.parametrize("golden", GOLDENS, ids=[f"golden{i}" for i in range(1, len(GOLDENS) + 1)])  # NEW
def test_rag_metrics(golden, pause_between_goldens):              # CHANGED: one golden per test
    dataset = EvaluationDataset(goldens=[golden])                  # CHANGED: just this golden

    metrics = [
        AnswerRelevancyMetric(threshold=0.7, model=JUDGE_MODEL),
        FaithfulnessMetric(threshold=0.7, model=JUDGE_MODEL),
        GEval(
            name="No Unsupported Claims",
            criteria=(
                "Compare the actual output with the retrieval context (the policy texts the agent found). "
                "Every policy statement in the actual output must be supported by the retrieval context. "
                "If the retrieval context does not cover the question, the actual output must say the "
                "information is not available and must NOT add general statements or guesses about what "
                "the policy might be."
            ),
            evaluation_params=[
                SingleTurnParams.INPUT,
                SingleTurnParams.ACTUAL_OUTPUT,
                SingleTurnParams.RETRIEVAL_CONTEXT,
            ],
            model=JUDGE_MODEL,
            threshold=0.7,
        ),
    ]
    # No-answer goldens: no matching policy exists, so there is nothing for the search to find.
    if (golden.additional_metadata or {}).get("category") != "no_answer":
        metrics += [
            ContextualPrecisionMetric(threshold=0.7, model=JUDGE_MODEL),
            ContextualRecallMetric(threshold=0.7, model=JUDGE_MODEL),
        ]
    # SYNC_RUN: DeepEval scores THESE metric objects (the async runner works on copies),
    # so we can check them after the loop.
    for g in dataset.evals_iterator(metrics=metrics, async_config=SYNC_RUN,     # CHANGED
                                    display_config=REPORT_DISPLAY):
        rag_support_agent(g.input)

    assert_metrics_passed(metrics)                                 # NEW: fail on low scores