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
from deepeval.evaluate.configs import DisplayConfig
from deepeval.metrics import GEval
from deepeval.test_case import SingleTurnParams

from config import JUDGE_MODEL, load_goldens


@observe(name="rag_support_agent")
def rag_support_agent(user_input: str) -> str:
    from apps.rag_agent.rag_agent import rag_support_agent as _rag_support_agent

    golden = get_current_golden()
    if golden and golden.expected_output:
        #write the expected answer on to the tarce
        update_current_trace(expected_output=golden.expected_output)
        #calls the real agen
    return _rag_support_agent(user_input)


def test_rag_metrics():
    dataset = EvaluationDataset(goldens=load_goldens("rag_goldens_v1.json"))

    metrics = [
        #ContextualPrecisionMetric(threshold=0.7, model=JUDGE_MODEL),
         #ContextualRecallMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
        #AnswerRelevancyMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
         FaithfulnessMetric(threshold=0.7, model=JUDGE_MODEL, include_reason=True),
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
        )
    ]
    for golden in dataset.evals_iterator(metrics=metrics,
                                         display_config=DisplayConfig(inspect_after_run=False)):
        rag_support_agent(golden.input)
