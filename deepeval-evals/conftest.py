"""
Shared pytest setup for the evals.

- This folder is put on sys.path (pytest does it for a root conftest.py), so evals can
  import `config` and `apps.*` without sys.path tricks in every file.
- Each test gets a marker from its folder: evals/agent -> agent, evals/rag -> rag, ...
  so you can run one group with `pytest -m rag`.
- If an API key is missing, the evals are skipped instead of failing on the first call.
"""

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

REQUIRED_KEYS = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY"]   # agents use Claude, the judge uses OpenAI
GROUPS = {"agent", "rag", "chatbot", "safety"}


def pytest_collection_modifyitems(config, items):
    missing = [key for key in REQUIRED_KEYS if not os.getenv(key)]
    for item in items:
        group = Path(str(item.fspath)).parent.name
        if group in GROUPS:
            item.add_marker(getattr(pytest.mark, group))
        if missing:
            item.add_marker(pytest.mark.skip(reason=f"missing {', '.join(missing)} (see env.example)"))
