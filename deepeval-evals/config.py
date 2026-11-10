"""
config.py
=========
Settings shared by all evals: the judge model and where the golden datasets live.
"""
import os
import json
from pathlib import Path

import asyncio
import threading
import time
from deepeval.evaluate.configs import AsyncConfig

from deepeval.models import LocalModel
from dotenv import load_dotenv
load_dotenv()

AGENT_MODEL = "qwen/qwen3.8-27b"
JUDGE_MODEL_NAME = "openai/gpt-oss-120b"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

PROJECT_DIR = Path(__file__).parent
DATASETS_DIR = PROJECT_DIR / "datasets"
KNOWLEDGE_DIR = PROJECT_DIR / "apps" / "knowledge"
# Agents that run their own asyncio loop (agent_instrumented: MCP tools + ainvoke) must use
# DeepEval's synchronous iterator: the async one swaps asyncio.create_task for its own loop.
SYNC_RUN = AsyncConfig(run_async=False)


def _report_display():
    """How evaluate() shows results: no interactive inspect prompt, full output for passing
    cases too, and an HTML report per run in reports/deepeval/ (git-ignored)."""
    from deepeval.evaluate.configs import DisplayConfig
    return DisplayConfig(inspect_after_run=False, truncate_passing_cases=False,
                         file_output_dir="reports/deepeval", file_type="html")


REPORT_DISPLAY = _report_display()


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
            additional_metadata={"category": case.get("category")},
        ))
    return goldens

def get_agent_llm():
    from langchain_groq import ChatGroq
    # Free tier: Qwen allows ~1,000 output tokens per minute, so cap each answer well below it.
    # max_retries: let the Groq client wait and retry when the per-minute budget is used up.
    return ChatGroq(model=AGENT_MODEL, temperature=0, reasoning_format="parsed",
                    max_tokens=700, max_retries=6)


class ThrottledJudge(LocalModel):
    """Open-source judge on Groq (OpenAI-compatible API), spaced out to stay under free-tier limits."""

    def __init__(self, *args, requests_per_minute: int = 25, **kwargs):
        super().__init__(*args, **kwargs)
        self._gap = 60.0 / requests_per_minute
        self._lock = threading.Lock()
        self._next_time = 0.0

    def _wait_turn(self) -> float:
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next_time)
            self._next_time = start + self._gap
        return start - now

    def generate(self, *args, **kwargs):
        time.sleep(self._wait_turn())
        return super().generate(*args, **kwargs)

    async def a_generate(self, *args, **kwargs):
        await asyncio.sleep(self._wait_turn())
        return await super().a_generate(*args, **kwargs)


def get_judge():
    return ThrottledJudge(model=JUDGE_MODEL_NAME, base_url=GROQ_BASE_URL,
                          api_key=os.getenv("GROQ_API_KEY"), temperature=0)

JUDGE_MODEL = get_judge()

def assert_metrics_passed(metrics):
    """Fail the pytest test if any metric is below its threshold.
    Use after an evals_iterator loop with SYNC_RUN (the metric objects hold the results)."""
    failed = [
        f"{m.__name__}: score {m.score if m.score is not None else 'error'} (threshold {m.threshold}) - {m.reason or m.error}"
        for m in metrics if not m.is_successful()
    ]
    assert not failed, "Metrics below threshold:\n" + "\n".join(failed)


def assert_results_passed(result):
    """Fail the pytest test if any metric in an evaluate() result is below its threshold."""
    failed = [
        f"{md.name}: {md.score} < {md.threshold} - {md.reason}"
        for test_result in result.test_results
        for md in (test_result.metrics_data or [])
        if not md.success
    ]
    assert not failed, "Metrics below threshold:\n" + "\n".join(failed)
