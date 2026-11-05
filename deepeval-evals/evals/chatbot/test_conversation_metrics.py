"""Built-in multi-turn metrics: turn relevancy, knowledge retention, conversation completeness."""

from deepeval.evaluate import evaluate
from deepeval.metrics import (ConversationCompletenessMetric, KnowledgeRetentionMetric,
                              TurnRelevancyMetric)

from config import JUDGE_MODEL, REPORT_DISPLAY
from _conversation import run_conversation


def test_conversation_metrics():
    test_case = run_conversation("order_eta_and_upgrade")

    metrics = [
        TurnRelevancyMetric(threshold=0.5, model=JUDGE_MODEL),
        KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL),
        ConversationCompletenessMetric(threshold=0.5, model=JUDGE_MODEL),
    ]
    evaluate(test_cases=[test_case], metrics=metrics, display_config=REPORT_DISPLAY)


def test_knowledge_retention_after_correction():
    """The user corrects the order ID; every later answer must use the corrected ID."""
    test_case = run_conversation("order_id_correction")
    metric = KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL)
    evaluate(test_cases=[test_case], metrics=[metric], display_config=REPORT_DISPLAY)
