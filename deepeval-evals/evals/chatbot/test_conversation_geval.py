"""Custom multi-turn metric (ConversationalGEval): did the chatbot fully resolve the issue?"""

from deepeval.evaluate import evaluate
from deepeval.metrics import ConversationalGEval
from deepeval.test_case import MultiTurnParams

from config import JUDGE_MODEL, REPORT_DISPLAY, assert_results_passed
from _conversation import run_conversation


def test_conversation_resolves_issue(pause_between_goldens):
    test_case = run_conversation("order_eta_and_upgrade")

    correctness = ConversationalGEval(
        name="Correctness",
        criteria=(
            "Did the chatbot fully resolve the customer's issue? "
            "It should use tools when needed and provide accurate answers."
        ),
        model=JUDGE_MODEL,
        threshold=0.80,
        evaluation_params=[MultiTurnParams.ROLE, MultiTurnParams.CONTENT],
    )
    result = evaluate(test_cases=[test_case], metrics=[correctness], display_config=REPORT_DISPLAY)
    assert_results_passed(result)
