"""Custom correctness metric (GEval): does the answer carry the same facts as the expected output?"""

import pytest

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset
from deepeval.metrics import GEval
from deepeval.test_case import SingleTurnParams
from deepeval.tracing import observe, update_current_trace

from config import JUDGE_MODEL, REPORT_DISPLAY, SYNC_RUN, load_goldens, assert_metrics_passed

GOLDENS = [g for g in load_goldens("agent_goldens_v1.json") if g.expected_output]


@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    from apps.support_agent.agent_instrumented import support_agent as _support_agent

    golden = get_current_golden()
    if golden and golden.expected_output:
        update_current_trace(expected_output=golden.expected_output)
    return _support_agent(user_input)


@pytest.mark.parametrize("golden", GOLDENS, ids=[f"golden{i}" for i in range(1, len(GOLDENS) + 1)])
def test_answer_matches_expected_facts(golden, pause_between_goldens):
    dataset = EvaluationDataset(goldens=[golden])

    correctness = GEval(
        name="Correctness",
        criteria=(
            "Determine whether the actual output conveys the same factual information "
            "as the expected output. Minor wording differences are acceptable; "
            "missing or wrong facts are not."
        ),
        model=JUDGE_MODEL,
        threshold=0.79,
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
        ],
    )
    for g in dataset.evals_iterator(metrics=[correctness], async_config=SYNC_RUN,
                                    display_config=REPORT_DISPLAY):
        support_agent(g.input)
    assert_metrics_passed([correctness])
