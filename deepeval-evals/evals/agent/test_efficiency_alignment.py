"""Several metrics on one run: prompt alignment, step efficiency, answer relevancy."""

from deepeval.dataset import EvaluationDataset
from deepeval.metrics import AnswerRelevancyMetric, PromptAlignmentMetric, StepEfficiencyMetric
from deepeval.tracing import observe

from config import JUDGE_MODEL, load_goldens


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    from apps.support_agent.agent_instrumented import support_agent as _support_agent
    return _support_agent(user_input)


def test_efficiency_alignment_relevancy():
    dataset = EvaluationDataset(goldens=load_goldens("agent_goldens_v1.json"))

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
    for golden in dataset.evals_iterator(metrics=metrics):
        support_agent(golden.input)
