"""Built-in multi-turn metrics: turn relevancy, knowledge retention, conversation completeness.

Each test FAILS when a metric is below its threshold.
"""

from deepeval.evaluate import evaluate
from deepeval.metrics import (ConversationCompletenessMetric, KnowledgeRetentionMetric,
                              TurnRelevancyMetric)

from config import JUDGE_MODEL, REPORT_DISPLAY, assert_results_passed
from _conversation import run_conversation


def test_conversation_metrics(pause_between_goldens):
    test_case = run_conversation("order_eta_and_upgrade")

    metrics = [
        TurnRelevancyMetric(threshold=0.5, model=JUDGE_MODEL),
        KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL),
        ConversationCompletenessMetric(threshold=0.5, model=JUDGE_MODEL),
    ]
    result = evaluate(test_cases=[test_case], metrics=metrics, display_config=REPORT_DISPLAY)
    assert_results_passed(result)


def test_knowledge_retention_after_correction(pause_between_goldens):
    """The user corrects the order ID; every later answer must use the corrected ID."""
    test_case = run_conversation("order_id_correction")
    metric = KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL)
    result = evaluate(test_cases=[test_case], metrics=[metric], display_config=REPORT_DISPLAY)
    assert_results_passed(result)