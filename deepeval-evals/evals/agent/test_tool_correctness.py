"""Tool correctness + task completion on the traced agent: did it call the expected tool?

One pytest test per golden, with a pause in between (see conftest.py), so the free-tier
judge stays under its per-minute limits.
"""

import pytest

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import TaskCompletionMetric, ToolCorrectnessMetric
from deepeval.tracing import observe, update_current_trace

from config import JUDGE_MODEL, REPORT_DISPLAY, SYNC_RUN, load_goldens, assert_metrics_passed

GOLDENS = [g for g in load_goldens("agent_goldens_v1.json") if g.expected_tools]


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    """Wrap the agent so the trace carries the expected values from the golden."""
    from apps.support_agent.agent_instrumented import support_agent as _support_agent

    golden = get_current_golden()
    if golden:
        if golden.expected_tools:
            update_current_trace(expected_tools=golden.expected_tools)
        if golden.expected_output:
            update_current_trace(expected_output=golden.expected_output)
    return _support_agent(user_input)


@pytest.mark.parametrize("golden", GOLDENS, ids=[f"golden{i}" for i in range(1, len(GOLDENS) + 1)])
def test_agent_calls_expected_tools(golden, pause_between_goldens):
    dataset = EvaluationDataset(goldens=[golden])        # just this one golden
    metrics = [
        TaskCompletionMetric(threshold=0.7, model=JUDGE_MODEL),
        ToolCorrectnessMetric(model=JUDGE_MODEL),
    ]
    # SYNC_RUN: this agent runs its own asyncio loop (MCP tools + ainvoke), which clashes
    # with DeepEval's async runner.
    for g in dataset.evals_iterator(metrics=metrics, async_config=SYNC_RUN,
                                    display_config=REPORT_DISPLAY):
        support_agent(g.input)
    assert_metrics_passed(metrics)
