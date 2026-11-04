"""Built-in multi-turn metrics: turn relevancy, knowledge retention, conversation completeness."""

from deepeval.evaluate import evaluate
from deepeval.metrics import (ConversationCompletenessMetric,
                              KnowledgeRetentionMetric,
                              TurnRelevancyMetric)

from config import JUDGE_MODEL
from _conversation import run_conversation
from deepeval.evaluate.configs import DisplayConfig


def test_conversation_metrics():
    test_case = run_conversation("order_eta_and_upgrade")

    metrics = [
        TurnRelevancyMetric(threshold=0.5, model=JUDGE_MODEL),
        KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL),
        ConversationCompletenessMetric(threshold=0.5, model=JUDGE_MODEL),
    ]
    evaluate(test_cases=[test_case], metrics=metrics,
             display_config=DisplayConfig(inspect_after_run=False, truncate_passing_cases=False,
                                          file_output_dir="reports/deepeval", file_type="html"))

def test_knowledge_retention_after_correction():
        test_case = run_conversation("order_id_correction")
        metric = KnowledgeRetentionMetric(threshold=0.5, model=JUDGE_MODEL)
        evaluate(test_cases=[test_case], metrics=[metric],
                 display_config=DisplayConfig(inspect_after_run=False, truncate_passing_cases=False,
                                              file_output_dir="reports/deepeval", file_type="html"))
