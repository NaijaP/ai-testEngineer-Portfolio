"""
config.py
=========
Settings shared by all evals: the judge model and where the golden datasets live.
"""

import json
from pathlib import Path

# The LLM that scores the outputs. Deliberately a different model (OpenAI) from the
# one the systems under test use (Claude), so the judge does not grade its own answers.
JUDGE_MODEL = "gpt-4o"

PROJECT_DIR = Path(__file__).parent
DATASETS_DIR = PROJECT_DIR / "datasets"
KNOWLEDGE_DIR = PROJECT_DIR / "apps" / "knowledge"


def load_json(file_name: str):
    """Read one file from datasets/."""
    with open(DATASETS_DIR / file_name, encoding="utf-8") as f:
        return json.load(f)


def load_goldens(file_name: str):
    """Turn a datasets/*.json file into DeepEval Golden objects."""
    from deepeval.dataset import Golden
    from deepeval.test_case import ToolCall

    goldens = []
    for case in load_json(file_name)["goldens"]:
        goldens.append(Golden(
            input=case["input"],
            expected_output=case.get("expected_output"),
            expected_tools=[ToolCall(name=name) for name in case.get("expected_tools", [])] or None,
        ))
    return goldens
