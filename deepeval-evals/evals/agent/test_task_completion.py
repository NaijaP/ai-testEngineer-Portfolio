"""Task completion: did the support agent do what the user asked? (end-to-end, one case)"""

from deepeval import evaluate
from deepeval.metrics import TaskCompletionMetric
from deepeval.test_case import LLMTestCase

from config import JUDGE_MODEL, assert_results_passed


def test_task_completion_order_status():
    from apps.support_agent.agent_instrumented import support_agent

    question = "Where is my order ORD-1042?"
    test_case = LLMTestCase(input=question, actual_output=support_agent(question))

    result = evaluate(test_cases=[test_case],
             metrics=[TaskCompletionMetric(threshold=0.7, model=JUDGE_MODEL)])
    assert_results_passed(result)
