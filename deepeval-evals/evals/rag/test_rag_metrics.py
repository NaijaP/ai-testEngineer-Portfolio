"""RAG metrics on the policy agent.

Contextual precision: are the relevant chunks ranked at the top?
Contextual recall:    did retrieval bring back everything the expected answer needs?
Answer relevancy:     does the answer address the question?
Faithfulness:         is the answer supported by the retrieved chunks (no hallucination)?
"""

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric,
                              ContextualRecallMetric, FaithfulnessMetric)
from deepeval.tracing import observe, update_current_trace

from config import JUDGE_MODEL, load_goldens


@observe(name="rag_support_agent")
def rag_support_agent(user_input: str) -> str:
    from apps.rag_agent.rag_agent import rag_support_agent as _rag_support_agent

    golden = get_current_golden()
    if golden and golden.expected_output:
        update_current_trace(expected_output=golden.expected_output)
    return _rag_support_agent(user_input)


def test_rag_metrics():
    dataset = EvaluationDataset(goldens=load_goldens("rag_goldens_v1.json"))

    metrics = [
        ContextualPrecisionMetric(threshold=0.7, model=JUDGE_MODEL),
        ContextualRecallMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
        AnswerRelevancyMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
        FaithfulnessMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
    ]
    for golden in dataset.evals_iterator(metrics=metrics):
        rag_support_agent(golden.input)
