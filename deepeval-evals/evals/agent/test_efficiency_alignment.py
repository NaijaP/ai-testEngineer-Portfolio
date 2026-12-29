"""Several metrics on one run: prompt alignment, step efficiency, answer relevancy."""

import pytest

from deepeval.dataset import EvaluationDataset
from deepeval.metrics import AnswerRelevancyMetric, GEval, PromptAlignmentMetric
from deepeval.test_case import SingleTurnParams
from deepeval.tracing import observe
from deepeval.tracing.context import current_trace_context

from config import JUDGE_MODEL, REPORT_DISPLAY, SYNC_RUN, load_goldens,assert_metrics_passed

GOLDENS = load_goldens("agent_goldens_v1.json")


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    from apps.support_agent.agent_instrumented import support_agent as _support_agent
    reply = _support_agent(user_input)
    # No tool used: DeepEval leaves None, which crashes Tool Efficiency. An empty list can be scored.
    trace = current_trace_context.get()
    if trace.tools_called is None:
        trace.tools_called = []
    return reply


@pytest.mark.parametrize("golden", GOLDENS, ids=[f"golden{i}" for i in range(1, len(GOLDENS) + 1)])
def test_efficiency_alignment_relevancy(golden, pause_between_goldens):
    dataset = EvaluationDataset(goldens=[golden])

    metrics = [
        PromptAlignmentMetric(
            prompt_instructions=[
                "Be polite: no rude, dismissive or blaming language. A greeting or warm wording is not required.",
                "Keep replies short: at most 3 sentences.",
                "Be helpful: answer the question that was asked.",
            ],
            threshold=0.7, model=JUDGE_MODEL,
        ),
        GEval(
            name="Tool Efficiency",
            criteria=(
                "Judge only the tools the agent called (tools called) against the user's request (input). "
                "The agent is efficient if it called only the tools the request needs and did not call the "
                "same tool with the same arguments more than once. For a single lookup, one tool call "
                "followed by the answer is optimal. Calling no tool is inefficient only if the answer "
                "needed data that only a tool can provide."
            ),
            evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.TOOLS_CALLED,
                               SingleTurnParams.ACTUAL_OUTPUT],
            threshold=0.7, model=JUDGE_MODEL,
        ),
        AnswerRelevancyMetric(threshold=0.7, model=JUDGE_MODEL),
    ]
    for g in dataset.evals_iterator(metrics=metrics, async_config=SYNC_RUN,
                                    display_config=REPORT_DISPLAY):
        support_agent(g.input)
    assert_metrics_passed(metrics)
