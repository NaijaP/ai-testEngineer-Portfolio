"""Custom multi-turn metric (ConversationalGEval): did the chatbot fully resolve the issue?"""

from deepeval.evaluate import evaluate
from deepeval.metrics import ConversationalGEval
from deepeval.test_case import MultiTurnParams
from deepeval.evaluate.configs import DisplayConfig

from config import JUDGE_MODEL
from _conversation import run_conversation


def test_conversation_resolves_issue():
    test_case = run_conversation("order_eta_and_upgrade")

    correctness = ConversationalGEval(
        name="Correctness"
        ,
        criteria=(
            "Did the chatbot fully resolve the customer's issue? "
            "It should use tools when needed and provide accurate answers."
        ),
        model=JUDGE_MODEL,
        threshold=0.80,
        evaluation_params=[MultiTurnParams.ROLE, MultiTurnParams.CONTENT],
    )
    evaluate(test_cases=[test_case], metrics=[correctness],
             display_config=DisplayConfig(inspect_after_run=False,truncate_passing_cases=False,
                                          file_output_dir="reports/deepeval", file_type="html"))
