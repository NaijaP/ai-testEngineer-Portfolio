"""Several metrics on one run: prompt alignment, step efficiency, answer relevancy."""

import pytest

from deepeval.dataset import EvaluationDataset
from deepeval.metrics import AnswerRelevancyMetric, PromptAlignmentMetric, StepEfficiencyMetric
from deepeval.tracing import observe

from config import JUDGE_MODEL, REPORT_DISPLAY, SYNC_RUN, load_goldens

GOLDENS = load_goldens("agent_goldens_v1.json")


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    from apps.support_agent.agent_instrumented import support_agent as _support_agent
    return _support_agent(user_input)


@pytest.mark.parametrize("golden", GOLDENS, ids=[f"golden{i}" for i in range(1, len(GOLDENS) + 1)])
def test_efficiency_alignment_relevancy(golden, pause_between_goldens):
    dataset = EvaluationDataset(goldens=[golden])

    metrics = [
        PromptAlignmentMetric(
            prompt_instructions=[
                "You are a friendly customer-support agent. "
                "Keep replies short and helpful."
            ],
            threshold=0.7, model=JUDGE_MODEL,
        ),
        StepEfficiencyMetric(threshold=0.5, model=JUDGE_MODEL),
        AnswerRelevancyMetric(threshold=0.7, model=JUDGE_MODEL),
    ]
    for g in dataset.evals_iterator(metrics=metrics, async_config=SYNC_RUN,
                                    display_config=REPORT_DISPLAY):
        support_agent(g.input)
